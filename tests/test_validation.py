import hashlib
import json
from math import exp

import numpy as np
import pytest

from optionlab.cli import run, verify
from optionlab.experiments import scenario_results


def test_common_shock_parity_matches_realized_stock():
    paths = 4096
    seed = 678
    rows = scenario_results(paths, seed)
    call, put = rows[:2]
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(2)[1])
    width = call["vol"] * np.sqrt(call["years"])
    a = call["spot"] * exp(-call["dividend"] * call["years"])
    paired_stock = a * np.exp(-(width**2) / 2) * np.cosh(width * rng.standard_normal(paths // 2))
    assert call["mc_parity_residual"] == pytest.approx(paired_stock.mean() - a, abs=2e-12)
    assert call["mc_parity_z"] == put["mc_parity_z"]
    assert call["mc_parity_se"] == pytest.approx(
        paired_stock.std(ddof=1) / np.sqrt(paths // 2), rel=0.15
    )


def test_report_replay_detects_corruption_and_reconciles_counts(tmp_path):
    folder = tmp_path / "study"
    run(folder, 17, 16, smoke=True)
    with pytest.raises(FileExistsError):
        run(folder, 17, 16, smoke=True)
    trials = folder / "trials.csv"
    trials.write_bytes(trials.read_bytes().rsplit(b"\n", 2)[0] + b"\n")
    with pytest.raises(ValueError, match="checksum mismatch"):
        verify(folder)
    receipt = folder / "manifest.json"
    manifest = json.loads(receipt.read_text())
    manifest["artifacts"]["trials.csv"] = hashlib.sha256(trials.read_bytes()).hexdigest()
    receipt.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="incomplete trials"):
        verify(folder)
