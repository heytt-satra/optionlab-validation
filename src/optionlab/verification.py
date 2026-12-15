"""Reconstruct price intervals and calibration diagnostics from recorded trials."""

from math import isclose, isfinite

import numpy as np
from scipy.stats import binomtest, t

from .experiments import (
    AUDIT_PATHS,
    AUDIT_SIZE,
    AUDIT_STREAM,
    CASES,
    GRID_STREAM,
    MARGIN,
    TARGET,
    trial_seed,
)
from .pricing import black_scholes


def _check_number(value, expected, field):
    if not isclose(float(value), expected, rel_tol=1e-10, abs_tol=1e-12):
        raise ValueError(f"inconsistent {field}")


def verify_intervals(rows, summary, config, *, audit):
    label, method, paths = summary["case"], summary["method"], int(summary["paths"])
    expected_n = AUDIT_SIZE if audit else config["repetitions"]
    if len(rows) != expected_n or int(summary["repetitions"]) != expected_n:
        raise ValueError("incomplete trials")
    if config["confidence"] != TARGET or config["pilot_pairs"] != 1024:
        raise ValueError("unexpected confidence or pilot protocol")
    stream = AUDIT_STREAM if audit else GRID_STREAM
    scenario = list(CASES).index(label)
    truth = black_scholes(CASES[label])
    observations = paths if method == "plain" else paths // 2
    pilot_paths = 2048 if method == "controlled" else 0
    critical = t.isf((1 - TARGET) / 2, observations - 1)
    hits = below = above = unresolved = 0
    errors = []
    standard_errors = []
    for index, row in enumerate(sorted(rows, key=lambda r: int(r["trial"]))):
        if int(row["trial"]) != index or int(row["seed"]) != trial_seed(
            config["seed"], stream, scenario, paths, index
        ):
            raise ValueError("incorrect trial index or random stream")
        if (row["case"], row["method"], int(row["paths"])) != (label, method, paths):
            raise ValueError("incorrect trial contract or estimator")
        if int(row["observations"]) != observations or int(row["pilot_paths"]) != pilot_paths:
            raise ValueError("incorrect independent observation count or pilot cost")
        value, se = float(row["value"]), float(row["se"])
        if not isfinite(value) or not isfinite(se) or se < 0:
            raise ValueError("invalid price or standard error")
        _check_number(row["reference"], truth, "reference price")
        _check_number(row["error"], value - truth, "price error")
        errors.append(value - truth)
        standard_errors.append(se)
        if row["status"] == "unresolved" and not row["low"] and not row["high"]:
            unresolved += 1
            covered = False
        elif row["status"] == "estimated" and se > 0:
            lo, hi = float(row["low"]), float(row["high"])
            _check_number(lo, value - critical * se, "lower endpoint")
            _check_number(hi, value + critical * se, "upper endpoint")
            covered = lo <= float(row["reference"]) <= hi
            below += hi < float(row["reference"])
            above += lo > float(row["reference"])
        else:
            raise ValueError("inconsistent interval status")
        if row["covered"] != str(covered):
            raise ValueError("incorrect coverage flag")
        hits += covered
    result = binomtest(hits, expected_n, TARGET)
    interval = result.proportion_ci(method="wilson")
    metrics = dict(
        observations=observations,
        pilot_paths=pilot_paths,
        coverage=hits / expected_n,
        coverage_low=interval.low,
        coverage_high=interval.high,
        unresolved=unresolved,
        bias=np.mean(errors),
        rmse=np.sqrt(np.mean(np.square(errors))),
        mean_se=np.mean(standard_errors),
        empirical_sd=np.std(errors, ddof=1),
    )
    if "hits" in summary or audit:
        metrics["hits"] = hits
    if audit:
        metrics.update(
            below=below,
            above=above,
            exact_p=result.pvalue,
            nominal=TARGET,
            margin=MARGIN,
            stream=AUDIT_STREAM,
            rms_se=np.sqrt(np.mean(np.square(standard_errors))),
        )
    for key, expected in metrics.items():
        _check_number(summary[key], expected, key)
    return interval


def verify_audit(rows, summary, config):
    if (summary["case"], summary["paths"], summary["method"]) != ("ATM call", AUDIT_PATHS, "controlled"):
        raise ValueError("unexpected calibration target")
    interval = verify_intervals(rows, summary, config, audit=True)
    if (
        summary["passed"] is not True
        or interval.low < TARGET - MARGIN
        or interval.high > TARGET + MARGIN
    ):
        raise ValueError("coverage calibration requires review: Wilson interval outside 94% to 96%")
