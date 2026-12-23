"""Budget checks must not treat unreadable paths as free space."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from forcing_atlas.budget import assert_room, directory_bytes, measure
from forcing_atlas.errors import BudgetError


class BudgetFailureTests(unittest.TestCase):
    def test_invalid_roots_do_not_report_free_space(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / "file"
            file.write_text("x")
            link = root / "link"
            link.symlink_to(root, target_is_directory=True)
            for invalid in (file, link, root / "absent"):
                with self.subTest(invalid=invalid):
                    with self.assertRaises(BudgetError):
                        assert_room(1, invalid)

    def test_scan_failure_is_not_zero_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            def fail(*args, onerror=None, **kwargs):
                if onerror:
                    onerror(PermissionError("scan denied"))
                return iter(())
            with patch("forcing_atlas.budget.os.walk", fail):
                for scan in (measure, directory_bytes):
                    with self.assertRaises(BudgetError):
                        scan(Path(tmp))

    def test_negative_stage_usage_is_rejected(self):
        from forcing_atlas.budget import assert_stage_budget
        with self.assertRaises(BudgetError):
            assert_stage_budget(-1, 20, "test")


if __name__ == "__main__":
    unittest.main()
