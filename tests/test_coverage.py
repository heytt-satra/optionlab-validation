from math import exp, sqrt

import numpy as np
import pytest
from scipy.stats import t

from optionlab.experiments import (
    AUDIT_PATHS,
    AUDIT_STREAM,
    GRID_STREAM,
    REFERENCE,
    audit_summary,
    price_trials,
    summarize,
    trial_seed,
)
from optionlab.verification import verify_intervals


def test_controlled_price_interval_from_independent_pair_calculation():
    """Reconstruct the original 128 estimates without using the production payoff or pilot code."""

    def pairs(stream, n):
        z = np.random.default_rng(stream).standard_normal(n)
        up = 100 * np.exp(0.2 * z - 0.02)
        down = 100 * np.exp(-0.2 * z - 0.02)
        strike = 100 * exp(-0.05)
        control = (up + down) / 2 - 100
        payoff = (np.maximum(up - strike, 0) + np.maximum(down - strike, 0)) / 2
        return control, payoff

    rows = price_trials("ATM call", REFERENCE, 0, AUDIT_PATHS, "controlled", 17, 128, GRID_STREAM)
    for row in rows:
        pilot, main = np.random.SeedSequence(row["seed"]).spawn(2)
        x, y = pairs(pilot, 1024)
        beta = np.cov(x, y)[0, 1] / np.var(x, ddof=1)
        x, y = pairs(main, 8192)
        adjusted = y - beta * x
        se = adjusted.std(ddof=1) / sqrt(8192)
        low, high = t.interval(0.95, 8191, loc=adjusted.mean(), scale=se)
        np.testing.assert_allclose(
            [row["value"], row["se"], row["low"], row["high"]],
            [adjusted.mean(), se, low, high],
            rtol=1e-12,
            atol=1e-12,
        )
    assert sum(row["covered"] for row in rows) == 117
    assert not {row["seed"] for row in rows}.intersection(
        trial_seed(17, AUDIT_STREAM, 0, AUDIT_PATHS, i) for i in range(10000)
    )


@pytest.mark.parametrize("hits,passed", [(9100, False), (9500, True), (9800, False)])
def test_coverage_gate_rejects_both_directions(hits, passed):
    hit = dict(
        covered=True,
        reference=1.0,
        low=0.0,
        high=2.0,
        se=0.5,
        error=0.0,
        status="estimated",
        pilot_paths=2048,
        observations=8192,
    )
    miss = dict(hit, covered=False, error=2.0, low=2.0, high=4.0)
    summary = audit_summary([hit] * hits + [miss] * (10000 - hits))
    assert summary["passed"] is passed
    assert summary["above"] == 10000 - hits


@pytest.mark.parametrize(
    "field,value", [("observations", "16384"), ("low", "0"), ("seed", "42"), ("se", "0")]
)
def test_reject_inconsistent_interval_evidence(field, value):
    records = price_trials("ATM call", REFERENCE, 0, AUDIT_PATHS, "controlled", 17, 4, GRID_STREAM)
    summary = summarize("ATM call", AUDIT_PATHS, "controlled", records)
    rows = [{k: str(v) for k, v in record.items()} for record in records]
    config = dict(repetitions=4, seed=17, confidence=0.95, pilot_pairs=1024)
    verify_intervals(rows, summary, config, audit=False)
    rows[0][field] = value
    with pytest.raises(ValueError):
        verify_intervals(rows, summary, config, audit=False)
