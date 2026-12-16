"""A date-only calendar axis cannot silently shift a zoned midnight."""

import unittest

from forcing_atlas.calendars import CivilDate
from forcing_atlas.errors import CalendarError
from forcing_atlas.timebase import parse_time_unit


class EpochTimezoneTest(unittest.TestCase):
    def test_rejects_nonzero_offsets_and_unconsumed_suffixes(self):
        for suffix in ("+05:30", "-03:30", "unknown", "+00:00 extra"):
            with self.subTest(suffix=suffix):
                with self.assertRaises(CalendarError):
                    parse_time_unit(f"days since 1850-01-01 00:00:00 {suffix}")

    def test_midnight_with_or_without_a_zero_zone(self):
        for suffix in ("", " 00:00:00", " 00:00:00 UTC", " 00:00:00 +00:00"):
            with self.subTest(suffix=suffix):
                parsed = parse_time_unit(f"days since 1850-01-01{suffix}")
                self.assertEqual(parsed.epoch, CivilDate(1850, 1, 1))
                self.assertEqual(parsed.days_per_unit, 1.0)
