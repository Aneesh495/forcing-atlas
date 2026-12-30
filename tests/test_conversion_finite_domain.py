import math
import unittest
import numpy as np
from forcing_atlas.conversions import (
    earth_surface_area_m2, zj_per_year_to_w_m2, w_m2_to_zj_per_year,
    ppm_co2_to_gtc, gtc_to_ppm_co2, co2_erf_from_concentration,
    myhre_1998_co2_forcing, rainfall_mm_day_to_kg_m2_s,
)
from forcing_atlas.errors import UnitError
from forcing_atlas.units import get_unit, convert_numeric, mixing_ratio, Species, UNITS

class ConversionFiniteDomainTests(unittest.TestCase):
    def test_dimensioned_unit_conversion_preserves_representable_target_and_missing(self):
        with np.errstate(all="raise"):
            src = get_unit("Gt")
            values = np.array([1e300, -1e300, np.nan])
            np.testing.assert_array_equal(convert_numeric(values, src, src), values)
            converted = convert_numeric(values, src, get_unit("Mt"))
            np.testing.assert_allclose(converted[:2], [1e303, -1e303], rtol=1e-14)
            self.assertTrue(np.isnan(converted[2]))
            with self.assertRaises(UnitError):
                convert_numeric(values, src, get_unit("kg"))
            with self.assertRaises(UnitError):
                convert_numeric(np.array([np.inf]), src, src)

    def test_nonfinite_and_nonpositive_physical_factors_rejected(self):
        pairs=[(earth_surface_area_m2,{"radius_m":math.inf}),
               (zj_per_year_to_w_m2,{"zj_per_year":np.array([1.]),"year_seconds":0.}),
               (w_m2_to_zj_per_year,{"flux":np.array([1.]),"year_seconds":math.nan}),
               (ppm_co2_to_gtc,{"ppm":np.array([1.]),"gtc_per_ppm":math.nan}),
               (gtc_to_ppm_co2,{"gtc":np.array([1.]),"gtc_per_ppm":math.inf}),
               (co2_erf_from_concentration,{"concentration_ppm":np.array([280.]),"reference_ppm":math.nan}),
               (co2_erf_from_concentration,{"concentration_ppm":np.array([280.]),"reference_ppm":280.,"doubling_erf_w_m2":math.inf}),
               (rainfall_mm_day_to_kg_m2_s,{"mm_per_day":np.array([1.]),"water_density_kg_m3":math.nan})]
        for func,kwargs in pairs:
            with self.subTest(func=func.__name__), self.assertRaises(UnitError):func(**kwargs)

    def test_log_ratio_does_not_overflow_and_nan_preserved(self):
        for func,alpha in [(co2_erf_from_concentration,3.93/math.log(2)),(myhre_1998_co2_forcing,5.35)]:
            self.assertAlmostEqual(func(np.array([1e300]),1e-300)[0],alpha*(math.log(1e300)-math.log(1e-300)))
            self.assertAlmostEqual(func(np.array([1e-300]),1e300)[0],alpha*(math.log(1e-300)-math.log(1e300)))
            self.assertTrue(np.isnan(func(np.array([math.nan]),280.)[0]))
            close=np.nextafter(280.,np.inf)
            self.assertAlmostEqual(func(np.array([close]),280.)[0],
                                   alpha*math.log1p((close-280.)/280.),places=27)
            with self.assertRaises(UnitError):func(np.array([math.inf]),280.)
            with self.assertRaises(UnitError):func(np.array([-1.]),280.)

    def test_energy_flux_conversion_keeps_representable_extreme_results(self):
        radius=1.
        actual=zj_per_year_to_w_m2(np.array([1e300,-1e300,math.nan]),radius_m=radius,year_seconds=1e300)
        self.assertTrue(np.isfinite(actual[:2]).all())
        np.testing.assert_allclose(actual[:2],[1e21/(4*math.pi),-1e21/(4*math.pi)],rtol=1e-15)
        self.assertTrue(np.isnan(actual[2]))
        out=w_m2_to_zj_per_year(np.array([1e300]),radius_m=radius,year_seconds=1e20)
        self.assertAlmostEqual(out[0]/1e300,4*math.pi/10)
        tiny=w_m2_to_zj_per_year(np.array([1e-300]),radius_m=1e-50,year_seconds=1e300)
        self.assertAlmostEqual(tiny[0]/1e-120,4*math.pi/10)

    def test_mixing_ratio_cannot_relabel_dimensioned_units(self):
        registry_before = set(UNITS)
        for name in ("kg", "Gt", "degC", "fraction", "K_anomaly"):
            with self.subTest(name=name), self.assertRaises(UnitError):
                mixing_ratio(Species.CO2, name)
        self.assertEqual(set(UNITS), registry_before)
        for prefix, scale in (("ppm", 1e-6), ("ppb", 1e-9), ("ppt", 1e-12)):
            unit = mixing_ratio(Species.CO2, prefix)
            self.assertTrue(unit.dimension.is_dimensionless())
            self.assertEqual(unit.scale, scale)
            self.assertIs(unit.species, Species.CO2)
            self.assertIs(mixing_ratio(Species.CO2, prefix), unit)

    def test_rainfall_conversion_retains_finite_extremes(self):
        with np.errstate(over="raise", invalid="raise", under="ignore"):
            actual = rainfall_mm_day_to_kg_m2_s(
                np.array([1e308, -1e308, math.nan, 0.0]), water_density_kg_m3=2000.0)
            np.testing.assert_allclose(actual[:2], [1e308/43200, -1e308/43200], rtol=1e-15)
            self.assertTrue(np.isnan(actual[2]))
            self.assertEqual(actual[3], 0.0)
            tiny = rainfall_mm_day_to_kg_m2_s(np.array([1e308]), water_density_kg_m3=5e-324)
            self.assertGreater(tiny[0], 0.0)
            self.assertAlmostEqual(tiny[0] / 1e-24, (1e308 * 5e-324 / 86400000) / 1e-24)
            np.testing.assert_allclose(rainfall_mm_day_to_kg_m2_s(np.array([1., 24.])),
                                       np.array([1., 24.])/86400, rtol=1e-15)
