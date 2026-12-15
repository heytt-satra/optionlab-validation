"""Predeclared scenarios and repeated-seed diagnostics for numerical error."""

from dataclasses import asdict, replace
from itertools import product
from math import exp, sinh, sqrt

import numpy as np
from scipy.stats import binomtest

from .differences import Bumps, finite_difference
from .pricing import Option, binomial, black_scholes, bounds, greeks, implied_vol
from .simulation import METHODS, simulate

REFERENCE = Option("call", 100.0, 100.0, 1.0, 0.05, 0.20)
CASES = {
    "ATM call": REFERENCE,
    "OTM put": Option("put", 100.0, 90.0, 0.5, -0.01, 0.3, 0.02),
    "Dividend call": Option("call", 100.0, 110.0, 2.0, 0.03, 0.35, 0.06),
}
STEPS = (8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096)


def scenario_grid():
    for k, t, v, (r, q) in product(
        (80.0, 100.0, 120.0), (0.25, 2.0), (0.15, 0.4), ((-0.01, 0.02), (0.05, 0.0))
    ):
        for kind in ("call", "put"):
            yield Option(kind, 100.0, k, t, r, v, q)


def scenario_results(paths, seed):
    rows = []
    for i, o in enumerate(scenario_grid()):
        reference = black_scholes(o)
        tree = binomial(o, 2048)
        other = replace(o, kind="put" if o.kind == "call" else "call")
        a, b = o.discounted
        parity = reference - black_scholes(other) - o.sign * (a - b)
        tree_parity = tree - binomial(other, 2048) - o.sign * (a - b)
        lo, hi = bounds(o)
        iv = implied_vol(o, reference)
        fd_delta, fd_vega = finite_difference(o)
        g = greeks(o)
        mc = simulate(o, paths=paths, seed=seed + i // 2, method="antithetic")
        row = dict(
            **asdict(o),
            analytic_price=reference,
            lower=lo,
            upper=hi,
            parity_residual=parity,
            crr_price=tree,
            crr_parity_residual=tree_parity,
            iv_recovered=iv,
            analytic_delta=g.delta,
            analytic_vega=g.vega,
            analytic_gamma=g.gamma,
            fd_delta=fd_delta,
            fd_vega=fd_vega,
            paths=paths,
            seed=seed + i // 2,
            itm_paths=mc.itm_paths,
        )
        for name in ("price", "delta", "vega"):
            for metric, value in asdict(getattr(mc, name)).items():
                row[f"mc_{name}_{metric}"] = value
        rows.append(row)
    # A call and put use the same shocks. Their difference is the discounted
    # stock minus discounted strike, so the covariance is known exactly.
    for call, put in zip(rows[::2], rows[1::2], strict=True):
        a = call["spot"] * exp(-call["dividend"] * call["years"])
        b = call["strike"] * exp(-call["rate"] * call["years"])
        residual = call["mc_price_value"] - put["mc_price_value"] - (a - b)
        parity_se = 2 * a * sinh(call["vol"] ** 2 * call["years"] / 2) / sqrt(paths)
        for row in (call, put):
            row.update(
                mc_parity_residual=residual, mc_parity_se=parity_se, mc_parity_z=residual / parity_se
            )
    return rows


def convergence():
    trees = []
    bumps = []
    for label, o in CASES.items():
        truth = black_scholes(o)
        for steps in STEPS:
            even = binomial(o, steps)
            odd = binomial(o, steps + 1)
            trees.append(
                dict(
                    case=label,
                    steps=steps,
                    analytic=truth,
                    even=even,
                    odd=odd,
                    even_error=even - truth,
                    odd_error=odd - truth,
                    adjacent_avg_error=(even + odd) / 2 - truth,
                )
            )
        g = greeks(o)
        for size in (0.05, 0.01, 0.001, 0.0001, 0.00001, 0.000001):
            delta, vega = finite_difference(o, Bumps(size, size))
            bumps.append(
                dict(
                    case=label,
                    relative_spot_bump=size,
                    absolute_vol_bump=size,
                    delta=delta,
                    vega=vega,
                    delta_error=delta - g.delta,
                    vega_error=vega - g.vega,
                )
            )
    return trees, bumps


def summarize(label, paths, method, records):
    errors = np.array([r["error"] for r in records])
    n = len(records)
    covered = sum(r["covered"] for r in records)
    interval = binomtest(covered, n).proportion_ci(method="wilson")
    return dict(
        case=label,
        paths=paths,
        method=method,
        repetitions=n,
        pilot_paths=records[0]["pilot_paths"],
        observations=records[0]["observations"],
        bias=float(errors.mean()),
        rmse=float(np.sqrt(np.mean(errors**2))),
        empirical_sd=float(errors.std(ddof=1)),
        mean_se=float(np.mean([r["se"] for r in records])),
        hits=covered,
        coverage=covered / n,
        coverage_low=interval.low,
        coverage_high=interval.high,
        unresolved=sum(r["status"] == "unresolved" for r in records),
    )


GRID_STREAM = 910
AUDIT_STREAM = 911
AUDIT_SIZE = 10_000
AUDIT_PATHS = 16_384
TARGET = 0.95
MARGIN = 0.01


def trial_seed(seed, stream, scenario, paths, trial):
    sequence = np.random.SeedSequence([seed, stream, scenario, paths, trial])
    return int(sequence.generate_state(1, dtype=np.uint64)[0])


def price_trials(label, option, scenario, paths, method, seed, repetitions, stream):
    truth = black_scholes(option)
    results = []
    for trial in range(repetitions):
        # Share shocks across methods within the grid, but reserve a separate stream for confirmation.
        child = trial_seed(seed, stream, scenario, paths, trial)
        estimate = simulate(option, paths=paths, method=method, seed=child, confidence=TARGET)
        price = estimate.price
        results.append(
            dict(
                case=label,
                paths=paths,
                method=method,
                trial=trial,
                seed=child,
                pilot_paths=estimate.pilot_paths,
                observations=estimate.observations,
                reference=truth,
                **asdict(price),
                error=price.value - truth,
                covered=price.low is not None and price.low <= truth <= price.high,
            )
        )
    return results


def audit_summary(records):
    summary = summarize("ATM call", AUDIT_PATHS, "controlled", records)
    n = len(records)
    summary.update(
        nominal=TARGET,
        margin=MARGIN,
        stream=AUDIT_STREAM,
        below=sum(r["high"] is not None and r["high"] < r["reference"] for r in records),
        above=sum(r["low"] is not None and r["low"] > r["reference"] for r in records),
        rms_se=float(np.sqrt(np.mean([r["se"] ** 2 for r in records]))),
        exact_p=binomtest(summary["hits"], n, TARGET).pvalue,
        passed=bool(
            summary["coverage_low"] >= TARGET - MARGIN and summary["coverage_high"] <= TARGET + MARGIN
        ),
    )
    return summary


def calibration(seed):
    rows = price_trials(
        "ATM call", REFERENCE, 0, AUDIT_PATHS, "controlled", seed, AUDIT_SIZE, AUDIT_STREAM
    )
    return audit_summary(rows), rows


def replications(seed, repetitions, budgets):
    summaries = []
    trials = []
    for scenario, (label, o) in enumerate(CASES.items()):
        for paths in budgets:
            comparison = []
            for method in METHODS:
                results = price_trials(label, o, scenario, paths, method, seed, repetitions, GRID_STREAM)
                trials.extend(results)
                comparison.append(summarize(label, paths, method, results))
            for row in comparison:
                ratio = (comparison[0]["empirical_sd"] / row["empirical_sd"]) ** 2
                row["variance_ratio"] = ratio
                row["cost_adjusted_ratio"] = ratio * paths / (paths + row["pilot_paths"])
            summaries.extend(comparison)
    return summaries, trials


def diagnostics(scenarios, trees, bumps, summaries):
    checks = []

    def limit(name, actual, tolerance):
        checks.append(
            dict(check=name, observed=float(actual), maximum=tolerance, passed=bool(actual <= tolerance))
        )

    for key in ("parity_residual", "crr_parity_residual"):
        limit(key, max(abs(r[key]) for r in scenarios), 1e-10)
    limit("paired_stock_martingale_max_abs_z", max(abs(r["mc_parity_z"]) for r in scenarios), 8.0)
    for name in ("delta", "vega"):
        limit(
            "bump_sweep_" + name + "_error",
            max(abs(r[name + "_error"]) for r in bumps if r["absolute_vol_bump"] == 0.0001),
            1e-5,
        )
    for key in ("analytic_price", "crr_price"):
        limit(
            key + "_bound_violation",
            max(max(r["lower"] - r[key], r[key] - r["upper"], 0.0) for r in scenarios),
            1e-10,
        )
    limit("volatility_round_trip", max(abs(r["vol"] - r["iv_recovered"]) for r in scenarios), 1e-8)
    for name, tolerance in (("delta", 5e-5), ("vega", 1e-4)):
        limit(
            "max_fd_" + name + "_error",
            max(abs(r["fd_" + name] - r["analytic_" + name]) for r in scenarios),
            tolerance,
        )
    limit(
        "finest_tree_error", max(abs(r["even_error"]) for r in trees if r["steps"] == STEPS[-1]), 0.005
    )
    for case in CASES:
        for method in METHODS:
            group = [r for r in summaries if r["case"] == case and r["method"] == method]
            ratio = group[-1]["rmse"] / group[0]["rmse"]
            limit(f"{case} / {method} / fine-to-coarse RMSE", ratio, 0.85)
    return checks
