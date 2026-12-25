"""Controlled identifiability evidence separate from the regularized fit."""
import unittest
import numpy as np

from forcing_atlas.calibrate import CalibrationWindow, calibrate_two_box, summarize_jacobian
from forcing_atlas.errors import CalibrationError


class LocalIdentifiabilityTests(unittest.TestCase):
    def test_duplicate_and_near_duplicate_columns_are_not_independent_support(self):
        a = np.array([1., 0., 0.])
        b = np.array([0., 1., 0.])
        for eps in (0., 1e-8):
            design = np.column_stack((a, a + eps*b))
            report = summarize_jacobian(design)
            self.assertEqual(report.effective_rank, 1)
            self.assertEqual(report.parameter_count, 2)
            self.assertLess(report.relative_singular_values[-1], 1e-6)
            self.assertEqual(summarize_jacobian(design * 1e200).effective_rank, 1)
        self.assertEqual(summarize_jacobian(np.column_stack((a,b))).effective_rank, 2)
        self.assertEqual(summarize_jacobian(np.zeros((3,4))).relative_singular_values, (0.,)*4)
        self.assertEqual(summarize_jacobian(np.ones((1,3))).effective_rank, 1)
        for invalid in (np.array([[np.nan]]), np.empty((0,2)), np.ones(3)):
            with self.assertRaises(CalibrationError):
                summarize_jacobian(invalid)

    def test_zero_forcing_fit_cannot_claim_independent_parameters(self):
        years = np.arange(1900, 1930)
        forcing = np.zeros(years.size)
        observations = np.zeros(years.size)
        window = CalibrationWindow(1900, 1924, 1900, 1909, 1925, 1929)
        first = calibrate_two_box(years, observations, forcing, window, particles=12)
        observations[25:] = 10.0
        second = calibrate_two_box(years, observations, forcing, window, particles=12)
        self.assertEqual(first.train_rmse_k, 0.)
        self.assertEqual(first.local_identifiability.effective_rank, 0)
        self.assertEqual(first.local_identifiability.parameter_count, 4)
        self.assertEqual(first.local_identifiability.training_observations, 25)
        self.assertEqual(first.local_identifiability, second.local_identifiability)
        self.assertGreater(second.holdout_rmse_k, first.holdout_rmse_k)
