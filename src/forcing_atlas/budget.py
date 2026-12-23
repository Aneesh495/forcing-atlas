"""Per-project byte accounting.

The cap is 5_000_000_000 bytes for this project. The accountant sums the
checkout, git objects, the virtualenv, acquired data, evidence, checkpoints,
web build caches, and the project-local temp and pip cache. It does not follow
symlinks, and it does not move work into another directory to hide it.

A write that would cross the cap raises BudgetError before the bytes land.
"""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path

from forcing_atlas.constants import PROJECT_DISK_CAP_BYTES
from forcing_atlas.errors import BudgetError


COUNTED_DIRS = (
    "data",
    "evidence",
    "checkpoints",
    ".venv",
    ".git",
    "web/node_modules",
    "web/.next",
    "web/out",
    "web/public/bundle",
    ".agent-local",
)


def project_root() -> Path:
    # src/forcing_atlas/budget.py -> repository root
    return Path(__file__).resolve().parents[2]


def _scan_error(error: OSError) -> None:
    raise BudgetError(f"unable to measure project storage: {error}") from error


def _file_bytes(path: Path) -> int:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return 0
    except OSError as error:
        _scan_error(error)
    if not stat.S_ISREG(info.st_mode):
        # Not a regular file. Directories and symlinks contribute nothing here.
        return 0
    return int(info.st_size)


def directory_bytes(root: Path) -> int:
    if not root.exists():
        return 0
    if root.is_symlink():
        return 0
    if root.is_file():
        return _file_bytes(root)
    total = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False, onerror=_scan_error):
        current = Path(dirpath)
        dirnames[:] = [name for name in dirnames if not (current / name).is_symlink()]
        for name in filenames:
            candidate = current / name
            if candidate.is_symlink():
                continue
            total += _file_bytes(candidate)
    return total


@dataclass(frozen=True, slots=True)
class DiskReport:
    cap_bytes: int
    used_bytes: int
    by_directory: dict[str, int]

    @property
    def remaining_bytes(self) -> int:
        return self.cap_bytes - self.used_bytes

    def to_dict(self) -> dict[str, object]:
        return {
            "cap_bytes": self.cap_bytes,
            "used_bytes": self.used_bytes,
            "remaining_bytes": self.remaining_bytes,
            "by_directory": dict(self.by_directory),
        }


def measure(root: Path | None = None) -> DiskReport:
    base = root or project_root()
    by_directory = {"root_files": 0, **dict.fromkeys(COUNTED_DIRS, 0), "other_files": 0}
    buckets = {Path(name): name for name in COUNTED_DIRS}
    if base.is_symlink() or not base.is_dir():
        raise BudgetError(f"project storage root must be a real directory: {base}")
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False, onerror=_scan_error):
        current = Path(dirpath)
        dirnames[:] = [name for name in dirnames if not (current / name).is_symlink()]
        relative = current.relative_to(base)
        if relative == Path("."):
            bucket = "root_files"
        else:
            bucket = next(
                (buckets[parent] for parent in (relative, *relative.parents) if parent in buckets),
                "other_files",
            )
        for name in filenames:
            candidate = current / name
            if not candidate.is_symlink():
                by_directory[bucket] += _file_bytes(candidate)
    return DiskReport(PROJECT_DISK_CAP_BYTES, sum(by_directory.values()), by_directory)


def assert_room(additional_bytes: int, root: Path | None = None) -> DiskReport:
    if additional_bytes < 0:
        raise BudgetError("additional_bytes cannot be negative")
    report = measure(root)
    if report.used_bytes + additional_bytes > report.cap_bytes:
        raise BudgetError(
            f"project disk cap {report.cap_bytes} bytes would be exceeded: "
            f"used {report.used_bytes}, requested additional {additional_bytes}"
        )
    return report


def assert_stage_budget(used_bytes: int, stage_cap_bytes: int, stage: str) -> None:
    """A stage cap is tighter than the project cap and is declared before the run."""

    if used_bytes < 0:
        raise BudgetError(f"{stage} used bytes cannot be negative")
    if stage_cap_bytes <= 0:
        raise BudgetError(f"{stage} stage cap must be positive")
    if used_bytes > stage_cap_bytes:
        raise BudgetError(
            f"{stage} used {used_bytes} bytes, above its stage cap {stage_cap_bytes}"
        )
    if stage_cap_bytes > PROJECT_DISK_CAP_BYTES:
        raise BudgetError(f"{stage} stage cap exceeds the project cap")
