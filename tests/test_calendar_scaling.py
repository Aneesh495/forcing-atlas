"""Calendar conversion must not walk one year at a time."""
import unittest
from unittest.mock import patch

from forcing_atlas import calendars
from forcing_atlas.calendars import CalendarKind, CivilDate, date_to_day_number, day_number_to_date


class CalendarScalingTests(unittest.TestCase):
    def test_distant_years_round_trip_with_bounded_work(self):
        epoch = CivilDate(0, 1, 1)
        for calendar in CalendarKind:
            cycle_years = 400 if calendar is CalendarKind.PROLEPTIC_GREGORIAN else 1
            cycle_days = {CalendarKind.PROLEPTIC_GREGORIAN: 146097,
                          CalendarKind.NOLEAP: 365,
                          CalendarKind.ALL_LEAP: 366,
                          CalendarKind.DAY_360: 360}[calendar]
            for cycle in (-20, 20):
                with self.subTest(calendar=calendar, cycle=cycle):
                    date = CivilDate(cycle * cycle_years, 1, 3)
                    expected = cycle * cycle_days + 2
                    with patch.object(calendars, "days_in_year", wraps=calendars.days_in_year) as years:
                        self.assertEqual(date_to_day_number(date, epoch, calendar), expected)
                        self.assertEqual(day_number_to_date(expected, epoch, calendar), date)
                        self.assertLessEqual(years.call_count, 400)

    def test_crosses_negative_gregorian_cycle_boundary(self):
        for year in (-801, -400, -1, 0, 399, 400, 801):
            date = CivilDate(year, 12, 31)
            next_year = CivilDate(year + 1, 1, 1)
            calendar = CalendarKind.PROLEPTIC_GREGORIAN
            self.assertEqual(date_to_day_number(next_year, date, calendar), 1)
            self.assertEqual(day_number_to_date(-1, next_year, calendar), date)


    def test_day_of_year_requires_integral_offset(self):
        from forcing_atlas.errors import CalendarError
        for calendar in CalendarKind:
            for invalid in (True, 1.5, 2.0, float("nan")):
                with self.subTest(calendar=calendar, invalid=invalid):
                    with self.assertRaises(CalendarError):
                        calendars.year_month_day_from_day_of_year(0, invalid, calendar)
            for ordinal in (1, 2, 60, calendars.days_in_year(0, calendar)):
                date = calendars.year_month_day_from_day_of_year(0, ordinal, calendar)
                self.assertEqual(calendars.day_of_year(date, calendar), ordinal)


if __name__ == "__main__":
    unittest.main()
