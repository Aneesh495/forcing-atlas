"""A date-only calendar axis cannot silently shift a zoned midnight."""

import unittest

import numpy as np

from forcing_atlas.calendars import CivilDate, CalendarKind, add_days, add_months, day_number_to_date
from forcing_atlas.errors import CalendarError
from forcing_atlas.timebase import align_annual, parse_time_unit, annualize_monthly, window_mean, month_weight_vector


class EpochTimezoneTest(unittest.TestCase):
    def test_rejects_nonzero_offsets_and_unconsumed_suffixes(self):
        for suffix in ("+05:30", "-03:30", "unknown", "+00:00 extra"):
            with self.subTest(suffix=suffix):
                with self.assertRaises(CalendarError):
                    parse_time_unit(f"days since 1850-01-01 00:00:00 {suffix}")

    def test_zero_values_do_not_make_malformed_clocks_valid(self):
        for clock in ("0", "00:00:00:00", "00:00:-0", "00:00:0e5", "000:00:00"):
            with self.subTest(clock=clock):
                with self.assertRaisesRegex(CalendarError, "illegal clock"):
                    parse_time_unit(f"days since 1850-01-01 {clock}")

    def test_nonzero_fraction_is_rejected_without_float_rounding(self):
        with self.assertRaisesRegex(CalendarError, "nonzero clock"):
            parse_time_unit("days since 1850-01-01 00:00:00." + "0" * 400 + "1")

    def test_midnight_with_or_without_a_zero_zone(self):
        for suffix in (
            "", " 00:00:00", " 00:00:00 UTC", " 00:00:00 +00:00", " 0:00", " 00:00:00.000 Z"
        ):
            with self.subTest(suffix=suffix):
                parsed = parse_time_unit(f"days since 1850-01-01{suffix}")
                self.assertEqual(parsed.epoch, CivilDate(1850, 1, 1))
                self.assertEqual(parsed.days_per_unit, 1.0)

class AnnualAlignmentTest(unittest.TestCase):
    def test_requires_one_dimensional_year_value_pairs(self):
        with self.assertRaisesRegex(CalendarError, "one-dimensional"):
            align_annual([[2001]], [[1.0]], [[2001]], [[2.0]])

    def test_rejects_duplicate_years_in_either_series(self):
        for left, right in (([2001, 2001], [2001]), ([2001], [2001, 2001])):
            with self.subTest(left=left, right=right):
                with self.assertRaisesRegex(CalendarError, "duplicate years"):
                    align_annual(left, [1.0] * len(left), right, [2.0] * len(right))

    def test_keeps_left_order_and_does_not_fill_gaps(self):
        result = align_annual([2003, 2002, 2001], [3, 2, 1], [2001, 2003], [10, 30])
        for actual, expected in zip(result, ([2003, 2001], [3, 1], [30, 10]), strict=True):
            np.testing.assert_array_equal(actual, expected)


class IntegralLabelsTest(unittest.TestCase):
    def test_rejects_fractional_and_non_numeric_labels_before_coercion(self):
        kind = CalendarKind.NOLEAP
        for bad in (2001.5, True, "2001", float("nan"), float("inf"), 2**63):
            with self.subTest(bad=bad):
                with self.assertRaises(CalendarError):
                    align_annual([bad], [1], [2001], [2])
                with self.assertRaises(CalendarError):
                    window_mean([bad], [1], 2001, 2001)
        for bad in (1.5, True, "1", float("nan"), 2**63):
            with self.subTest(bad_month=bad):
                with self.assertRaises(CalendarError):
                    annualize_monthly([1], [2001], [bad], kind, min_coverage=.01)
                with self.assertRaises(CalendarError):
                    month_weight_vector(2001, [bad], kind)

    def test_finite_whole_numeric_labels_remain_valid(self):
        years, a, b = align_annual([2001.0], [1], np.array([2001], dtype=np.uint64), [2])
        np.testing.assert_array_equal(years, [2001])
        np.testing.assert_array_equal(a, [1])
        np.testing.assert_array_equal(b, [2])
        np.testing.assert_array_equal(month_weight_vector(2001, [1.0, 2.0], CalendarKind.NOLEAP), [31, 28])


class DiscreteCalendarOffsets(unittest.TestCase):
    def test_no_fractional_or_text_offset_coercion(self):
        for method in (day_number_to_date,):
            for bad in (1.5,-0.5,"2",True,np.bool_(True)):
                with self.subTest(method=method,bad=bad), self.assertRaises(CalendarError):
                    method(bad,CivilDate(2024,1,1),CalendarKind.NOLEAP)
        for method in (add_days,add_months):
            for bad in (1.5,-0.5,"2",True,np.bool_(True)):
                with self.subTest(method=method,bad=bad), self.assertRaises(CalendarError):
                    method(CivilDate(2024,1,1),bad,CalendarKind.NOLEAP)
    def test_integer_and_numpy_integer_offsets(self):
        kind=CalendarKind.PROLEPTIC_GREGORIAN
        self.assertEqual(add_days(CivilDate(2024,3,1),np.int64(-1),kind),CivilDate(2024,2,29))
        self.assertEqual(add_months(CivilDate(2024,3,31),-1,kind),CivilDate(2024,2,29))
