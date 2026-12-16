"""Calendar-year bounds are authoritative, including sub-day midpoints."""
import numpy as np
import pytest

from forcing_atlas.calendars import CalendarKind
from forcing_atlas.errors import CalendarError
from forcing_atlas.timebase import TimeAxis, parse_time_unit


@pytest.mark.parametrize(
    ("calendar", "day_counts"),
    [(CalendarKind.PROLEPTIC_GREGORIAN, (366, 365)),
     (CalendarKind.NOLEAP, (365, 365)), (CalendarKind.DAY_360, (360, 360))],
)
def test_bounded_midpoints_can_fall_between_midnights(calendar, day_counts):
    first, second = day_counts
    axis = TimeAxis(
        np.array([first * 12, first * 24 + second * 12]),
        parse_time_unit("hours since 2000-01-01"), calendar,
        np.array([[0, first * 24], [first * 24, (first + second) * 24]]),
    )
    assert axis.years_if_annual().tolist() == [2000, 2001]


def test_half_day_bounds_do_not_round_to_calendar_year():
    axis = TimeAxis(
        np.array([183]), parse_time_unit("days since 2000-01-01"),
        CalendarKind.PROLEPTIC_GREGORIAN, np.array([[0.25, 366.25]]),
    )
    with pytest.raises(CalendarError, match="midnight"):
        axis.years_if_annual()
