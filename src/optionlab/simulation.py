"""Exact terminal-law Monte Carlo. Independent observations drive all standard errors."""

from dataclasses import dataclass
from math import isfinite, sqrt

import numpy as np
from scipy.stats import t

from .differences import Bumps
from .pricing import Option

METHODS = ("plain", "antithetic", "controlled")


@dataclass(frozen=True)
class Estimate:
    value: float
    se: float
    low: float | None
    high: float | None
    status: str


@dataclass(frozen=True)
class Result:
    method: str
    paths: int
    pilot_paths: int
    observations: int
    confidence: float
    price: Estimate
    delta: Estimate
    vega: Estimate
    beta: tuple[float, ...]
    itm_paths: int


def _payoff(o, z):
    a, b = o.discounted
    discounted_stock = a * np.exp(o.width * z - 0.5 * o.width**2)
    return np.maximum(o.sign * (discounted_stock - b), 0.0), discounted_stock - a


def _draw(o, stencil, normals, paired):
    up, down, higher, lower, ds, dv = stencil
    z = np.concatenate((normals, -normals)) if paired else normals
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        price, control = _payoff(o, z)
        delta = (_payoff(up, z)[0] - _payoff(down, z)[0]) / ds
        vega = (_payoff(higher, z)[0] - _payoff(lower, z)[0]) / dv
        values = np.column_stack((price, delta, vega, control))
        if paired:
            half = len(normals)
            values = (values[:half] + values[half:]) * 0.5
    return values, int(np.count_nonzero(price))


def _pilot(o, stencil, rng, size):
    values, _ = _draw(o, stencil, rng.standard_normal(size), True)
    centered = values - values.mean(axis=0)
    denom = np.sum(centered[:, 3] ** 2)
    if denom <= np.finfo(float).tiny:
        return np.zeros(3)
    return np.sum(centered[:, :3] * centered[:, 3:4], axis=0) / denom


def simulate(
    o: Option,
    *,
    paths=65536,
    method="antithetic",
    seed=17,
    confidence=0.95,
    bumps=Bumps(),
    chunk=8192,
    pilot_pairs=1024,
) -> Result:
    if method not in METHODS:
        raise ValueError("unknown simulation method")
    paired = method != "plain"
    if type(paths) is not int or paths < 4 or (paired and paths % 2):
        raise ValueError("need at least four paths and an even count for paired estimators")
    if type(chunk) is not int or chunk < 1 or type(pilot_pairs) is not int or pilot_pairs < 2:
        raise ValueError("invalid chunk or pilot size")
    if type(seed) is not int or seed < 0 or not 0 < confidence < 1 or (1 + confidence) / 2 == 1:
        raise ValueError("invalid seed or confidence level")
    stencil = bumps.stencil(o)
    pilot_seed, main_seed = np.random.SeedSequence(seed).spawn(2)
    rng = np.random.default_rng(main_seed)
    controlled = method == "controlled"
    beta = (
        _pilot(o, stencil, np.random.default_rng(pilot_seed), pilot_pairs) if controlled else np.zeros(3)
    )
    total = paths // 2 if paired else paths
    count = hits = 0
    mean = np.zeros(3)
    m2 = np.zeros(3)
    # Parallel variance merge keeps memory proportional to the chunk size.
    while count < total:
        size = min(chunk, total - count)
        draws, itm = _draw(o, stencil, rng.standard_normal(size), paired)
        hits += itm
        samples = draws[:, :3] - draws[:, 3:4] * beta
        batch_mean = samples.mean(axis=0)
        change = batch_mean - mean
        m2 += np.sum((samples - batch_mean) ** 2, axis=0) + change**2 * (count * size / (count + size))
        mean += change * (size / (count + size))
        count += size
    critical = float(t.ppf((1 + confidence) / 2, count - 1))
    estimates = []
    for index in range(3):
        value = float(mean[index])
        se = sqrt(m2[index] / (count - 1) / count)
        if not isfinite(value) or not isfinite(se):
            raise ArithmeticError("nonfinite simulation moment")
        deterministic = o.years == 0 or (o.vol == 0 and index != 2)
        if deterministic:
            estimates.append(Estimate(value, 0.0, value, value, "deterministic"))
        elif se == 0 or (index == 0 and not hits):
            estimates.append(Estimate(value, se, None, None, "unresolved"))
        else:
            estimates.append(
                Estimate(value, se, value - critical * se, value + critical * se, "estimated")
            )
    return Result(
        method,
        paths,
        2 * pilot_pairs if controlled else 0,
        count,
        confidence,
        *estimates,
        tuple(float(v) for v in beta),
        hits,
    )
