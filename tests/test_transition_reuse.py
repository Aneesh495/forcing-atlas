"""Exact trajectory conformance and per-step eigen-decomposition work."""
import numpy as np
import pytest

import forcing_atlas.ebm as ebm


def literal(parameters, forcing, dt, initial):
    matrix = ebm.system_matrix(parameters)
    state = initial.as_array()
    states = [state.copy()]
    for force in forcing.tolist():
        transition = ebm.matrix_exponential(matrix, dt)
        if parameters.lambda_w_m2_k == 0.0:
            state = np.array([state[0] + force * dt / parameters.c_surface_w_yr_m2_k, state[1]])
        else:
            target = ebm.equilibrium(parameters, force)
            state = target + transition @ (state - target)
        states.append(state.copy())
    return np.asarray(states)


@pytest.mark.parametrize("params", [
    ebm.TwoBoxParameters(1.2, 0.7, 8, 100),
    ebm.TwoBoxParameters(0.5, 2.0, 4, 300),
    ebm.TwoBoxParameters(1.5, 0, 8, 100),
    ebm.TwoBoxParameters(0, 0, 10, 50),
])
@pytest.mark.parametrize("dt", [0.125, 1.0, 2.5])
@pytest.mark.parametrize("count", [1, 17, 256])
def test_exact_transition_reuse(monkeypatch, params, dt, count):
    rng = np.random.default_rng(173)
    forcing = rng.uniform(-3, 5, count)
    initial = ebm.InitialAnomaly(0.25, -0.125)
    want = literal(params, forcing, dt, initial)
    original = ebm.matrix_exponential
    calls = []

    def tracked(matrix, years):
        calls.append(years)
        return original(matrix, years)

    monkeypatch.setattr(ebm, "matrix_exponential", tracked)
    times, states = ebm.integrate(params, forcing, dt, method="eigen", initial=initial)
    assert np.array_equal(times, np.arange(count + 1) * dt)
    assert np.array_equal(states, want)
    assert len(calls) == (0 if params.lambda_w_m2_k == 0 else 1)


def test_exact_reuse_long_calibration_shaped_series(monkeypatch):
    params = ebm.TwoBoxParameters(1.3, 0.8, 8, 120)
    forcing = np.linspace(-1, 4, 2048)
    initial = ebm.InitialAnomaly(0.4, -0.1)
    want = literal(params, forcing, 1.0, initial)
    original = ebm.matrix_exponential
    calls = 0
    def tracked(matrix, years):
        nonlocal calls
        calls += 1
        return original(matrix, years)
    monkeypatch.setattr(ebm, "matrix_exponential", tracked)
    _, got = ebm.integrate(params, forcing, 1.0, method="eigen", initial=initial)
    assert np.array_equal(got, want)
    assert calls == 1  # literal path executed 2048
