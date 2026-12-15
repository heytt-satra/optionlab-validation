"""Discounted European prices under Black–Scholes–Merton and CRR."""

from dataclasses import dataclass, replace
from math import exp, expm1, isfinite, log, pi, sqrt

import numpy as np
from scipy.optimize import brentq
from scipy.special import log_ndtr, ndtr
from scipy.stats import binom


@dataclass(frozen=True)
class Option:
    kind: str
    spot: float
    strike: float
    years: float
    rate: float
    vol: float
    dividend: float = 0.0

    def __post_init__(self):
        if self.kind not in ("call", "put"):
            raise ValueError("kind must be call or put")
        values = (self.spot, self.strike, self.years, self.rate, self.vol, self.dividend)
        if not all(isfinite(x) for x in values):
            raise ValueError("inputs must be finite")
        if min(self.spot, self.strike) <= 0 or min(self.vol, self.years) < 0:
            raise ValueError("positive spot and strike and nonnegative maturity and volatility required")
        if max(abs(self.rate * self.years), abs(self.dividend * self.years)) > 600:
            raise ValueError("discount factors outside supported numerical range")
        if not all(isfinite(x) and x > 0 for x in self.discounted) or self.width > 30:
            raise ValueError("discounted values or total volatility outside supported numerical range")

    @property
    def sign(self):
        return 1 if self.kind == "call" else -1

    @property
    def discounted(self):
        return self.spot * exp(-self.dividend * self.years), self.strike * exp(-self.rate * self.years)

    @property
    def width(self):
        return self.vol * sqrt(self.years)


@dataclass(frozen=True)
class Greeks:
    delta: float
    vega: float
    gamma: float | None


def bounds(o: Option) -> tuple[float, float]:
    a, b = o.discounted
    lower = max(o.sign * (a - b), 0.0)
    if o.years == 0:
        return lower, lower
    return lower, a if o.kind == "call" else b


def _d1(o):
    a, b = o.discounted
    return (log(a) - log(b)) / o.width + o.width / 2


def black_scholes(o: Option) -> float:
    """Evaluate the OTM leg in log space, then recover intrinsic value by parity."""
    a, b = o.discounted
    intrinsic = bounds(o)[0]
    if not o.width:
        return intrinsic
    d1 = _d1(o)
    d2 = d1 - o.width
    if a <= b:
        large, small = log(a) + log_ndtr(d1), log(b) + log_ndtr(d2)
    else:
        large, small = log(b) + log_ndtr(-d2), log(a) + log_ndtr(-d1)
    if large == -np.inf:
        return intrinsic
    return intrinsic + exp(large) * (-expm1(min(0.0, small - large)))


def greeks(o: Option) -> Greeks:
    a, b = o.discounted
    carry = exp(-o.dividend * o.years)
    if not o.width:
        kink = a == b
        delta = o.sign * carry * (0.5 if kink else float(o.sign * (a - b) > 0))
        right_vega = a * sqrt(o.years / (2 * pi)) if kink else 0.0
        return Greeks(delta, right_vega, None if kink else 0.0)
    d1 = _d1(o)
    density = exp(-0.5 * d1 * d1) / sqrt(2 * pi)
    return Greeks(
        float(o.sign * carry * ndtr(o.sign * d1)),
        a * density * sqrt(o.years),
        carry * density / (o.spot * o.width),
    )


def implied_vol(o: Option, market: float) -> float:
    low, high = bounds(o)
    if not o.years or not isfinite(market) or not low <= market < high:
        raise ValueError("no identifiable finite volatility at this maturity and price")
    if market == low:
        return 0.0

    def residual(vol):
        return black_scholes(replace(o, vol=vol)) - market

    upper = min(0.5, 29.99 / sqrt(o.years))
    while residual(upper) < 0:
        if upper >= 29.99 / sqrt(o.years):
            raise ValueError("implied volatility outside supported range")
        upper = min(2 * upper, 29.99 / sqrt(o.years))
    return brentq(residual, 0.0, upper, xtol=1e-13)


def binomial(o: Option, steps: int, *, rollback: bool = False) -> float:
    """CRR tree via terminal binomial tails or explicit backward induction."""
    if type(steps) is not int or steps < 1:
        raise ValueError("steps must be a positive integer")
    if not o.width:
        return bounds(o)[0]
    dt = o.years / steps
    h = o.vol * sqrt(dt)
    drift = (o.rate - o.dividend) * dt
    if abs(drift) >= h:
        raise ValueError("CRR requires d < exp((r-q)dt) < u; increase steps")
    p = expm1(drift + h) / expm1(2 * h)
    if not 0 < p < 1:
        raise ValueError("unrepresentable risk-neutral probability")
    if rollback:
        log_nodes = log(o.spot) + (2 * np.arange(steps + 1) - steps) * h
        with np.errstate(over="raise"):
            values = np.maximum(o.sign * (np.exp(log_nodes) - o.strike), 0.0)
        discount = exp(-o.rate * dt)
        for _ in range(steps):
            values = discount * (p * values[1:] + (1 - p) * values[:-1])
        return float(values[0])
    # Tilting by the stock numeraire converts the asset leg to a second binomial tail.
    threshold = (log(o.strike) - log(o.spot) + steps * h) / (2 * h)
    cutoff = int(np.clip(np.floor(threshold), -1, steps))
    stock_p = p * exp(h - drift)
    if not 0 < stock_p <= 1:
        raise ValueError("unrepresentable stock-measure probability")
    a, b = o.discounted
    tail = binom.sf if a <= b else binom.cdf
    direction = 1 if a <= b else -1
    otm = direction * (a * tail(cutoff, steps, stock_p) - b * tail(cutoff, steps, p))
    return float(bounds(o)[0] + max(otm, 0.0))
