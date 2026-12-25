import unittest
import numpy as np
from forcing_atlas.calendars import CalendarKind, CivilDate, add_days, add_months, day_number_to_date
from forcing_atlas.errors import CalendarError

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
