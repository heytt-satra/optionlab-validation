from dataclasses import replace
import numpy as np
import pytest

from optionlab.differences import finite_difference
from optionlab.pricing import Option, black_scholes, greeks
from optionlab.simulation import simulate, METHODS

CONTRACT = Option("call", 100, 100, 1, 0.03, 0.25, 0.01)


def test_pair_means_are_the_sampling_units():
    seed = 888
    result = simulate(CONTRACT, paths=2000, seed=seed, chunk=73)
    z = np.random.default_rng(np.random.SeedSequence(seed).spawn(2)[1]).standard_normal(1000)
    a, b = CONTRACT.discounted

    def payoff(x):
        return np.maximum(a * np.exp(CONTRACT.width * x - CONTRACT.width**2 / 2) - b, 0)

    pairs = (payoff(z) + payoff(-z)) / 2
    assert result.observations == len(pairs)
    assert result.price.value == pytest.approx(pairs.mean())
    assert result.price.se == pytest.approx(pairs.std(ddof=1) / np.sqrt(len(pairs)))


@pytest.mark.parametrize("method", METHODS)
def test_convergence_greeks_and_chunk_invariance(method):
    result = simulate(CONTRACT, method=method, paths=65536, seed=73)
    repeated = simulate(CONTRACT, method=method, paths=65536, seed=73, chunk=1007)
    g = greeks(CONTRACT)
    delta, vega = finite_difference(CONTRACT)
    np.testing.assert_allclose([delta, vega], [g.delta, g.vega], rtol=2e-5)
    for key, truth in (("price", black_scholes(CONTRACT)), ("delta", delta), ("vega", vega)):
        estimate = getattr(result, key)
        assert abs(estimate.value - truth) < 5 * estimate.se
        assert estimate.value == pytest.approx(getattr(repeated, key).value, abs=2e-11)
        assert estimate.se == pytest.approx(getattr(repeated, key).se, abs=2e-11)
    assert result.pilot_paths == (2048 if method == "controlled" else 0)


def test_variance_reduction_at_fixed_production_budget():
    errors = [simulate(CONTRACT, method=m).price.se for m in METHODS]
    assert errors[2] < errors[1] < errors[0]


def test_zero_variance_and_no_hits_are_distinct():
    deterministic = simulate(replace(CONTRACT, years=0), paths=10)
    assert deterministic.price.status == "deterministic"
    rare = simulate(replace(CONTRACT, strike=1000, vol=0.05), paths=32)
    assert rare.price.status == "unresolved" and rare.price.low is None


@pytest.mark.parametrize(
    "kwargs", [{"method": "invalid"}, {"paths": 7}, {"confidence": 1}, {"chunk": 0}, {"seed": -2}]
)
def test_bad_experiment(kwargs):
    with pytest.raises(ValueError):
        simulate(CONTRACT, **kwargs)
