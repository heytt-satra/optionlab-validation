from dataclasses import replace
from math import exp, sqrt

import numpy as np
import pytest
import QuantLib as ql

from optionlab.differences import Bumps, finite_difference
from optionlab.pricing import Option, black_scholes, binomial, bounds, greeks, implied_vol

BASE = Option("call", 100, 100, 1, 0.05, 0.2)


@pytest.mark.parametrize("kind", ["call", "put"])
def test_quantlib_and_arbitrage_grid(kind):
    for strike in (70, 100, 130):
        for years in (0.02, 0.5, 3):
            for rate, dividend in ((-0.03, 0.02), (0.08, 0)):
                for vol in (0.1, 0.45):
                    o = Option(kind, 100, strike, years, rate, vol, dividend)
                    payoff = ql.PlainVanillaPayoff(
                        ql.Option.Call if kind == "call" else ql.Option.Put, strike
                    )
                    ref = ql.BlackCalculator(
                        payoff,
                        100 * exp((rate - dividend) * years),
                        vol * sqrt(years),
                        exp(-rate * years),
                    )
                    g = greeks(o)
                    np.testing.assert_allclose(
                        [black_scholes(o), g.delta, g.vega, g.gamma],
                        [ref.value(), ref.delta(100), ref.vega(years), ref.gamma(100)],
                        rtol=2e-9,
                        atol=2e-11,
                    )
                    low, high = bounds(o)
                    assert low - 1e-12 <= black_scholes(o) <= high + 1e-12
                    other = black_scholes(replace(o, kind="put" if kind == "call" else "call"))
                    assert o.sign * (black_scholes(o) - other) == pytest.approx(
                        o.discounted[0] - o.discounted[1], abs=2e-12
                    )


def test_textbook_and_recovery():
    assert black_scholes(BASE) == pytest.approx(10.450583572185565, abs=2e-13)
    assert black_scholes(Option("call", 60, 65, 0.25, 0.08, 0.30)) == pytest.approx(2.1334, abs=5e-5)
    for kind in ("call", "put"):
        for vol in (0.05, 0.2, 1.2, 3.0):
            o = replace(BASE, kind=kind, vol=vol, dividend=0.01)
            assert implied_vol(replace(o, vol=0.7), black_scholes(o)) == pytest.approx(vol, abs=2e-11)
            assert implied_vol(o, bounds(o)[0]) == 0
            with pytest.raises(ValueError):
                implied_vol(o, bounds(o)[1])


@pytest.mark.parametrize("kind", ["call", "put"])
def test_crr_equivalence_and_error_envelope(kind):
    o = replace(BASE, kind=kind, rate=-0.01, dividend=0.02, strike=107)
    for n in (1, 2, 5, 16, 31, 100, 251):
        assert binomial(o, n) == pytest.approx(binomial(o, n, rollback=True), abs=2e-10)
    assert abs(binomial(o, 8192) - black_scholes(o)) < 0.001
    assert abs(binomial(o, 8192) - black_scholes(o)) < abs(binomial(o, 8) - black_scholes(o))


def test_expiry_deterministic_limit_and_kink():
    for t, vol in ((0, 0.2), (1, 0)):
        o = replace(BASE, years=t, vol=vol, rate=0)
        assert binomial(o, 50) == black_scholes(o) == 0
        assert greeks(o).gamma is None and greeks(o).delta == 0.5
        assert finite_difference(o)[1] == pytest.approx(greeks(o).vega, abs=1e-6)
    assert black_scholes(replace(BASE, vol=0)) == pytest.approx(100 - 100 * exp(-0.05))
    with pytest.raises(ValueError):
        implied_vol(replace(BASE, years=0), 0)


def test_strike_monotonicity_and_convexity():
    prices = np.array([black_scholes(replace(BASE, strike=k)) for k in range(50, 151, 2)])
    assert np.all(np.diff(prices) < 0) and np.all(np.diff(prices, n=2) > 0)
    assert black_scholes(replace(BASE, strike=300, vol=0.10)) > 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("spot", 0),
        ("strike", -1),
        ("vol", -0.1),
        ("rate", float("nan")),
        ("years", -1),
        ("dividend", float("inf")),
        ("kind", "other"),
    ],
)
def test_bad_inputs(field, value):
    with pytest.raises(ValueError):
        replace(BASE, **{field: value})


def test_bad_discretization():
    with pytest.raises(ValueError, match="increase steps"):
        binomial(replace(BASE, vol=0.01), 1)
    with pytest.raises(ValueError):
        binomial(BASE, 0)
    with pytest.raises(ValueError):
        Bumps(spot_fraction=1)
