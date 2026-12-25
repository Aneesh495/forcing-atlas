"""Finite intensive fields remain finite even when raw weighted sums overflow."""
import unittest
import numpy as np
from forcing_atlas.grids import regular_grid
from forcing_atlas.regrid import remap_field

class RemapFiniteRange(unittest.TestCase):
    def test_constant_extreme_field_identity(self):
        grid=regular_grid(2,4,name="coarse")
        for sign in (-1,1):
            field=np.full(grid.shape,sign*1e308)
            for policy in ("intensive","zero_fill"):
                result=remap_field(field,grid,grid,policy=policy)
                self.assertTrue(np.isfinite(result.values).all())
                np.testing.assert_allclose(result.values,field,rtol=2e-15)
                np.testing.assert_allclose(result.coverage,1.0,rtol=1e-14)
    def test_opposed_extreme_fields_and_missing_cell(self):
        source=regular_grid(2,4,name="source")
        target=regular_grid(1,1,name="target")
        field=np.array([[1e308,1e308,-1e308,-1e308],
                        [1e308,1e308,-1e308,-1e308]])
        result=remap_field(field,source,target)
        self.assertTrue(np.isfinite(result.values).all())
        self.assertLess(abs(float(result.values[0,0])),1e294)
        field[:]=1e308
        field[0,0]=np.nan
        result=remap_field(field,source,target,policy="zero_fill")
        self.assertAlmostEqual(float(result.values[0,0]/1e308),.875,places=13)
        self.assertAlmostEqual(float(result.coverage[0,0]),.875,places=13)
