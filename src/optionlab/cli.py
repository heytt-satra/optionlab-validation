"""Quote contracts, run fixed validation protocols, or verify a saved experiment."""

import argparse
import csv
import hashlib
import json
import platform
import shutil
import sys
import tempfile
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

import numpy as np
import scipy

from .differences import Bumps, finite_difference
from .experiments import CASES, STEPS, convergence, diagnostics, replications, scenario_results
from .pricing import Option, binomial, black_scholes, bounds, greeks, implied_vol
from .report import render
from .simulation import METHODS, simulate

FILES = {
    "scenarios.csv",
    "tree.csv",
    "bumps.csv",
    "summary.csv",
    "trials.csv",
    "checks.json",
    "report.html",
}


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def encode(value):
    return json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + "\n"


def quote(args):
    option = Option(args.kind, args.spot, args.strike, args.years, args.rate, args.vol, args.dividend)
    bumps = Bumps(args.spot_bump, args.vol_bump)
    delta, vega = finite_difference(option, bumps)
    output = dict(
        contract=asdict(option),
        analytic=black_scholes(option),
        bounds=bounds(option),
        greeks=asdict(greeks(option)),
        finite_difference=dict(delta=delta, vega=vega, **asdict(bumps)),
        tree=dict(steps=args.steps, price=binomial(option, args.steps)),
        simulation=asdict(
            simulate(
                option,
                method=args.method,
                paths=args.paths,
                seed=args.seed,
                confidence=args.confidence,
                bumps=bumps,
            )
        ),
    )
    if args.market is not None:
        output["implied_vol"] = implied_vol(option, args.market)
    print(encode(output), end="")


def run(directory, seed, repetitions):
    if seed < 0 or not 16 <= repetitions <= 4096:
        raise ValueError("seed must be nonnegative and repetitions in [16,4096]")
    if directory.exists():
        raise FileExistsError("use a new run directory")
    config = dict(
        seed=seed,
        repetitions=repetitions,
        budgets=[1024, 4096, 16384],
        grid_paths=65536,
        confidence=0.95,
        pilot_pairs=1024,
        bumps=asdict(Bumps()),
        tree_steps=STEPS,
        cases={k: asdict(v) for k, v in CASES.items()},
    )
    scenarios = scenario_results(config["grid_paths"], seed)
    trees, bumps = convergence()
    summaries, trials = replications(seed, repetitions, config["budgets"])
    checks = diagnostics(scenarios, trees, bumps, summaries)
    directory.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=directory.parent, prefix=".optionlab-"))
    try:
        for name, rows in (
            ("scenarios", scenarios),
            ("tree", trees),
            ("bumps", bumps),
            ("summary", summaries),
            ("trials", trials),
        ):
            with (stage / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        (stage / "checks.json").write_text(encode(checks), encoding="utf-8")
        (stage / "report.html").write_text(
            render(config, scenarios, trees, summaries, checks), encoding="utf-8"
        )
        manifest = dict(
            schema=1,
            config=config,
            environment=dict(
                python=platform.python_version(),
                platform=platform.platform(),
                numpy=np.__version__,
                scipy=scipy.__version__,
                optionlab=version("optionlab-validation"),
            ),
            source={p.name: digest(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
            artifacts={name: digest(stage / name) for name in sorted(FILES)},
        )
        (stage / "manifest.json").write_text(encode(manifest), encoding="utf-8")
        stage.rename(directory)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    verify(directory)


def verify(directory):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema") != 1 or set(manifest["artifacts"]) != FILES:
        raise ValueError("unexpected manifest schema or file set")
    for name, expected in manifest["artifacts"].items():
        if digest(directory / name) != expected:
            raise ValueError(f"checksum mismatch: {name}")
    config = manifest["config"]

    def records(name):
        with (directory / name).open(encoding="utf-8", newline="") as file:
            return list(csv.DictReader(file))

    trials = records("trials.csv")
    summaries = records("summary.csv")
    expected = {
        (case, str(n), method)
        for case in config["cases"]
        for n in config["budgets"]
        for method in METHODS
    }
    groups = {key: [] for key in expected}
    for row in trials:
        groups[(row["case"], row["paths"], row["method"])].append(row)
    for row in summaries:
        key = (row["case"], row["paths"], row["method"])
        group = groups.pop(key)
        if sorted(int(t["trial"]) for t in group) != list(range(config["repetitions"])):
            raise ValueError(f"incomplete trials in {key}")
        errors = np.array([float(t["value"]) - float(t["reference"]) for t in group])
        covered = sum(
            t["low"] != "" and float(t["low"]) <= float(t["reference"]) <= float(t["high"])
            for t in group
        )
        np.testing.assert_allclose(
            [float(row["rmse"]), float(row["coverage"]), float(row["bias"])],
            [np.sqrt(np.mean(errors**2)), covered / len(group), np.mean(errors)],
            rtol=1e-10,
            atol=1e-12,
        )
    if groups:
        raise ValueError("missing summary cells")
    checks = json.loads((directory / "checks.json").read_text(encoding="utf-8"))
    failures = [r["check"] for r in checks if not r["passed"] or r["observed"] > r["maximum"]]
    if not checks or failures:
        raise ValueError(f"validation checks failed: {failures}")
    print(
        f"Verified {len(trials)} trials, {len(summaries)} summaries and {len(checks)} checks in {directory}"
    )


def main():
    parser = argparse.ArgumentParser(description="European option valuation and model validation")
    sub = parser.add_subparsers(dest="command", required=True)
    price = sub.add_parser("price", help="return one JSON quote")
    price.add_argument("--kind", choices=["call", "put"], required=True)
    for name in ("spot", "strike", "years", "rate", "vol"):
        price.add_argument("--" + name, type=float, required=True)
    price.add_argument("--dividend", type=float, default=0.0)
    price.add_argument("--market", type=float, help="optional premium to invert")
    price.add_argument("--steps", type=int, default=2048)
    price.add_argument("--method", choices=METHODS, default="antithetic")
    price.add_argument("--paths", type=int, default=65536)
    price.add_argument("--confidence", type=float, default=0.95)
    price.add_argument("--spot-bump", type=float, default=0.001)
    price.add_argument("--vol-bump", type=float, default=0.0001)
    price.add_argument("--seed", type=int, default=17)
    experiment = sub.add_parser("validate", help="run contract grid and replication studies")
    experiment.add_argument("--out", type=Path, required=True)
    experiment.add_argument("--seed", type=int, default=17)
    experiment.add_argument("--repetitions", type=int, default=128)
    check = sub.add_parser(
        "verify", help="rehash files and reconcile summaries to independent replications"
    )
    check.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "price":
            quote(args)
        elif args.command == "validate":
            run(args.out, args.seed, args.repetitions)
        else:
            verify(args.directory)
    except (ArithmeticError, ValueError, OSError, KeyError, AssertionError) as exc:
        print(f"optionlab: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc


if __name__ == "__main__":
    main()
