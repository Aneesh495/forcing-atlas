import subprocess
import sys
from pathlib import Path

import pytest

# Commands run before `forcing-atlas acquire` printed a multi-line traceback
# ending in MissingDataError instead of the one-line reason.
ROOT = Path(__file__).resolve().parents[1]


def run_cli(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "forcing_atlas.cli", *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env={"PYTHONPATH": str(ROOT / "src"), "PATH": ""},
    )


needs_data = {"acquire", "train", "cmip-sample"}


@pytest.mark.parametrize("command", ["calibrate", "hindcast", "scenario", "export-atlas", "walkthrough", "studies"])
def test_missing_inputs_are_reported_on_one_line(tmp_path: Path, command: str) -> None:
    result = run_cli(tmp_path, command)
    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    lines = result.stderr.strip().splitlines()
    assert len(lines) == 1, result.stderr
    assert lines[0].startswith("forcing-atlas: missing ")
    assert "Run the acquirer" in lines[0]


def test_usage_errors_keep_their_exit_status(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "calibrate", "--particles", "0")
    assert result.returncode == 2
    assert "--particles must be positive" in result.stderr
