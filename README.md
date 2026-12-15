# OptionLab

A reproducible validation lab for European vanilla options under constant volatility, continuously compounded rates and a continuous dividend yield. All prices are per unit of the underlying. All experiment inputs are synthetic.

## Verified v1.1.0 results

[Release v1.1.0](https://github.com/heytt-satra/optionlab-validation/releases/tag/v1.1.0) · [Release build](https://github.com/heytt-satra/optionlab-validation/actions/runs/49531510689) · [GitHub-hosted validation](https://github.com/heytt-satra/optionlab-validation/actions/runs/49531830104) · [Offline HTML report](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.1.0/OptionLab-v1.1.0-report.html) · [Full validation archive](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.1.0/OptionLab-v1.1.0-validation.zip)

**The independent study passed at 94.86% coverage.** Each trial priced a one-year call with spot and strike 100, volatility 20%, rate 5% and zero yield. A hit means the nominal 95% Monte Carlo price interval included the Black–Scholes price of 10.450584. The last column measures uncertainty in the hit rate.

| Controlled estimator, 16,384 production paths | Hits / trials | Observed coverage | 95% Wilson interval |
| --- | ---: | ---: | ---: |
| Original v1.0.0 grid | 117 / 128 | 91.41% | 85.27%–95.13% |
| Expanded v1.1.0 grid, including the original trials | 476 / 512 | 92.97% | 90.42%–94.88% |
| Independent v1.1.0 calibration | 9,486 / 10,000 | 94.86% | 94.41%–95.28% |

The expanded grid still falls below nominal coverage and its Wilson interval narrowly excludes 95%. The 384 added trials contributed 359 hits. The separate study used fresh draws and a larger sample to check whether the shortfall persisted. Its empirical standard deviation of price estimates was **0.021702**, close to the root mean square of the reported standard errors, **0.021624**. Of the 514 misses, 236 intervals lay below the reference price and 278 above. All trials produced usable intervals. The evidence is consistent with sampling variation in the original result. We kept the pricing and interval formulas unchanged.

The cloud run passed all 20 numerical checks and the separate calibration check. It recorded 13,824 grid trials across 27 comparisons plus 10,000 calibration trials. The downloaded results agreed with the local run, including the original 128-trial sequence for this comparison. The maximum absolute price difference across 48 contracts against QuantLib was 4.62 × 10⁻¹⁴.

[Python wheel](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.1.0/optionlab_validation-1.1.0-py3-none-any.whl) · [Image digest](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.1.0/image.txt) · [Wheel and image receipt checksums](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.1.0/SHA256SUMS)

The runner used `ghcr.io/heytt-satra/optionlab-validation@sha256:537b5341a2bcfc53eaec1aceff97668695fc286bae13bb6dfa45f771353622b6`. The validation archive SHA-256 is `1d7d7dda62802c63713912622cfae63af082e75536f1f074edef96d9b663d87c`. With v1.1.0 installed, verify the archived evidence from an authenticated checkout.

```sh
gh release download v1.1.0 -p OptionLab-v1.1.0-validation.zip
python -m zipfile -e OptionLab-v1.1.0-validation.zip runs/v1.1.0
optionlab verify runs/v1.1.0/validation
```

## Why the original coverage was 91.4%

A nominal 95% price interval has a long-run coverage target. Its observed hit rate varies across finite sets of trials. In v1.0.0 the controlled one-year at-the-money call produced **117 hits out of 128**. Seven intervals ended below the analytic price and four started above it. Under a 95% hit probability the standard deviation of a 128-trial proportion is 1.93 percentage points. The exact probability of 117 or fewer hits is 5.66% for a fixed comparison. The two-sided exact binomial p-value is 0.0675. The case was highlighted from a grid of 27 comparisons, so these original probabilities are descriptive.

The original 95% Wilson interval for the hit rate was 85.27%–95.13%. The regression test independently reconstructs all 128 estimates and endpoints from the raw Gaussian shocks. Each trial estimates its stock coefficient on 1,024 independent pilot pairs. It then estimates the residual standard error from 8,192 independent production **pair averages** with 8,191 degrees of freedom. Because the control is centered and the pilot independent, the conditional expected price is the same for every fitted coefficient. That independence makes the conditional standard error appropriate. The Student-t interval remains an approximation for non-normal residuals. [Independent reconstruction](tests/test_coverage.py)

Version 1.1.0 adds a **separate calibration check**. With the contract, pilot, path count, price interval formula and seed 17 held fixed, stream 911 supplies 10,000 new trials. Stream 910 retains the original trials in the expanded 512-trial grid. The calibration criterion was fixed before measuring the new stream. Its entire 95% Wilson interval must lie within 94%–96%, a one-percentage-point tolerance around nominal coverage. A failed check preserves the evidence and exits nonzero. The result applies to this contract, estimator and production budget. Rerunning the same streams on another machine checks reproducibility and adds no independent observations.

## Historical v1.0.0 benchmark

[Release v1.0.0](https://github.com/heytt-satra/optionlab-validation/releases/tag/v1.0.0) · [Download the offline report](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.0.0/OptionLab-v1.0.0-report.html) · [Full validation archive](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.0.0/OptionLab-v1.0.0-validation.zip) · [Release build](https://github.com/heytt-satra/optionlab-validation/actions/runs/49460912328) · [Hosted validation](https://github.com/heytt-satra/optionlab-validation/actions/runs/49461218614)

The GitHub-hosted run passed **20 numerical checks** across 48 grid contracts and 3,456 Monte Carlo trials. The release used Python 3.12.16, NumPy 2.3.1, SciPy 1.16.1 and seed 17. The reference run on Windows and the Linux release agreed on all 27 comparisons of RMSE, bias, coverage, mean standard error and variance ratios within a relative tolerance of 1e−9 and an absolute tolerance of 1e−11.

For a one-year European call with spot and strike 100, volatility 20%, rate 5% and zero yield, the analytic price was **10.450584**. The 2,048-step tree returned **10.449607**. A separate controlled Monte Carlo quote using 65,536 production paths returned **10.460845** with a 95% interval of **[10.440012, 10.481678]**.

The replication study below used 16,384 production paths and 128 independent trials per row. The final column divides plain sample variance by estimator sample variance, then charges for 2,048 pilot paths when applicable. Values above 1 indicate lower estimated variance per path budget.

| Contract | Estimator | Price RMSE | 95% interval coverage | Cost-adjusted ratio |
| --- | --- | ---: | ---: | ---: |
| At-the-money call | Plain | 0.122619 | 96.1% | 1.00× |
| At-the-money call | Antithetic | 0.072827 | 96.9% | 2.81× |
| At-the-money call | Antithetic + stock control | 0.024622 | 91.4% | 21.90× |
| Out-of-the-money put | Plain | 0.054579 | 96.1% | 1.00× |
| Out-of-the-money put | Antithetic | 0.046850 | 96.1% | 1.36× |
| Out-of-the-money put | Antithetic + stock control | 0.019708 | 93.8% | 6.74× |
| Dividend-paying call | Plain | 0.216192 | 97.7% | 1.00× |
| Dividend-paying call | Antithetic | 0.234191 | 94.5% | 0.85× |
| Dividend-paying call | Antithetic + stock control | 0.020876 | 93.8% | 93.36× |

The controlled estimator had the lowest observed RMSE for each of these contracts. Its at-the-money intervals covered the reference price in 117 of 128 trials, or 91.4%. The Wilson interval for the coverage rate was 85.3%–95.1%. For the dividend-paying call, antithetic sampling alone had higher empirical RMSE than plain sampling in this run. These results illustrate why both error and coverage are retained for each contract.

Across the 48 grid contracts, the largest absolute price difference from an independent QuantLib 1.40 calculation was 4.62 × 10⁻¹⁴. Both analytic and tree prices satisfied the no-arbitrage bounds. The maximum absolute errors of the default finite-difference Delta and Vega against their analytic values were 3.23 × 10⁻⁶ and 5.29 × 10⁻⁶ respectively. At 4,096 steps the largest absolute tree error among the three convergence cases was 0.0004882.

**Release files** · [Python wheel](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.0.0/optionlab_validation-1.0.0-py3-none-any.whl) · [Image digest](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.0.0/image.txt) · [Wheel and digest checksums](https://github.com/heytt-satra/optionlab-validation/releases/download/v1.0.0/SHA256SUMS)

The validation archive SHA-256 is `411663a1475134aab4aff3d4f1aa55e1924ebb3625a8ab2c45dc314fc189488a`. After installing the package, reproduce the integrity check from an authenticated checkout.

```sh
gh release download v1.0.0 -p OptionLab-v1.0.0-validation.zip
python -m zipfile -e OptionLab-v1.0.0-validation.zip runs/release
optionlab verify runs/release/validation
```

## Build journal

1. Establish the pricing contract, package metadata and independent reference dependency. Time is in years. Rates and volatility are decimal fractions. Vega measures a unit change in volatility.
2. Implement discounted parity and bounds, tail-stable Black–Scholes–Merton pricing, analytic Delta, Gamma and Vega, bracketed implied volatility, a CRR terminal-tail engine and an independent rollback path. Define the shared spot and volatility bumps.
3. Implement exact risk-neutral terminal sampling, pair-level uncertainty, an independent control-variate pilot and common random numbers for bumped Greeks. Cross-check the analytic engine against QuantLib and compare both tree implementations.
4. Add a JSON quote CLI, 48-contract grid, adjacent-step tree study, bump sweep and independent replication study with Wilson coverage intervals. Save raw trials and an offline report in a new directory, then verify checksums and reconcile summaries.
5. Build a non-root Linux image with pinned dependencies. Run regression tests in a separate build stage, smoke-test the installed CLI on a read-only filesystem and publish the wheel, image digest, provenance and SBOM. The hosted job pulls by digest and preserves the evidence.
6. Check put–call parity against the actual simulated stock and its analytic sampling error. Exercise missing-trial detection, test bump sensitivity and add a side-by-side Greek comparison to the HTML report.
7. Run 28 tests, tag the release and verify the downloaded wheel and digest receipt against their checksums. Dispatch the full validation on a fresh runner using the tagged image.
8. Verify the downloaded archive, compare the installed source hashes against the wheel and tagged checkout, recompute the 48 reference prices and Greeks with QuantLib, and reconcile the Linux and Windows experiments. Attach the report and original archive to the release and verify both downloads byte for byte.
9. Reproduce the 117 hits, independently check every endpoint, retain the original grid stream and add a disjoint 10,000-trial calibration study. Verify observation counts, seeds, interval endpoints, miss direction, coverage, uncertainty and the decision from the recorded evidence.
10. Run 36 tests and publish v1.1.0. Pull the released image by digest on GitHub Actions, repeat the expanded grid and calibration, then recompute the hit counts and Wilson limits from the downloaded trials. Compare with local results, check the original trial sequence, and verify both release downloads byte for byte.

## Quick start

Use Python 3.11–3.13 in an activated virtual environment. The pricing runtime requires NumPy and SciPy. The development extra adds pytest, Ruff and the independent QuantLib reference engine.

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
ruff check src tests
optionlab price --kind call --spot 100 --strike 100 --years 1 --rate .05 --vol .20 --market 10.450583572185565 --method controlled
optionlab validate --seed 17 --repetitions 512 --out runs/reference
optionlab verify runs/reference
```

Open `runs/reference/report.html` directly in a browser. The report is self-contained. Use a fresh output path for each run. A failed numerical gate preserves the completed evidence and returns a nonzero exit status. Invalid inputs fail before publication.

The quote command returns JSON. Add `--dividend .02` for a 2% continuous yield. Supply `--market` to invert a premium, `--steps` for the tree depth, `--paths` for the production budget, `--confidence` for the interval level and `--seed` for replay. Use `--method plain`, `antithetic` or `controlled`. The default is 65,536 antithetic paths and a 2,048-step tree. Paired estimates require even path counts.

```python
from optionlab.pricing import Option, black_scholes, binomial, greeks
from optionlab.simulation import simulate

put = Option("put", spot=100, strike=90, years=0.5, rate=-0.01, vol=0.30, dividend=0.02)
print(black_scholes(put), binomial(put, 2048), greeks(put))
print(simulate(put, method="controlled", paths=65536, seed=17).price)
```

## Pricing conventions

The contract is European, with exercise only at maturity. The model assumes frictionless trading, deterministic constant rates and yields, constant lognormal volatility and a strictly positive spot and strike. The caller supplies a year fraction. Settlement calendars, discrete dividends, early exercise, volatility surfaces, jumps and live market feeds are outside the model. The experiments measure numerical and sampling error conditional on these assumptions.

Let A = S exp(−qT) and B = K exp(−rT). The parity identity is C − P = A − B. A call lies between max(A − B, 0) and A. A put lies between max(B − A, 0) and B. The expiry value equals intrinsic value. At zero volatility the discounted payoff is deterministic.

| Engine | Calculation | Validation |
| --- | --- | --- |
| Black–Scholes–Merton | Evaluate the out-of-the-money leg with log normal CDFs and a stable exponential difference. Recover intrinsic value by parity. | Compare prices, Delta, Gamma and Vega with QuantLib on 72 contracts, plus reference premiums and strike convexity tests. |
| Cox–Ross–Rubinstein | Use reciprocal up/down factors and risk-neutral transition probabilities. Two binomial tails value the asset and cash legs. | Compare with explicit backward induction on small trees. Track even and odd depth errors and their average up to 4,096 and 4,097 steps. Reject invalid probabilities and request a finer tree. |
| Risk-neutral Monte Carlo | Sample the exact discounted terminal stock A exp(σ√T Z − σ²T/2) for a standard normal Z. Discounted strike is B. | Compare with the analytic expectation, check the discounted stock moment and report repeated-sample error and coverage. Exact terminal sampling removes time-discretization error for these payoffs. |

The analytic and fast tree routines use parity internally. Their parity residuals measure consistency. Independent reference prices, full rollback and the Monte Carlo stock-moment diagnostic provide complementary tests. The textbook call with spot 60 and strike 65 uses the reference value 2.1334 from the QuantLib European option fixtures. [QuantLib reference cases](https://github.com/lballabio/QuantLib/blob/master/test-suite/europeanoption.cpp)

## Greeks and inversion

Delta is the price change per unit of spot. Gamma measures the spot curvature. Vega measures a 1.0 change in decimal volatility. Divide by 100 for one volatility point. The default symmetric bumps are 0.1% of spot and 0.0001 absolute volatility. Adjust them with `--spot-bump` and `--vol-bump`. Volatility uses a forward difference if a central bump would cross zero. At a deterministic payoff kink the analytic convention uses midpoint Delta, undefined Gamma and right-hand Vega.

Every bumped Monte Carlo payoff reuses the base draw, so the error estimate is calculated from paired payoff differences. Its interval quantifies sampling uncertainty in the bumped derivative. The six-size analytic bump sweep isolates finite-difference bias and cancellation. Brent's method brackets implied volatility from zero, expanding the upper bracket as needed. The lower price bound gives zero implied volatility. Expired options and premiums at or above the upper bound have no identifiable finite solution. Extreme inputs can lose time value at floating-point precision. The implementation rejects total volatility above 30 and discount exponents outside ±600.

## Experiment protocol

1. Cross strikes 80, 100 and 120 with maturities 0.25 and 2 years, volatilities 15% and 40%, and rate/yield pairs of −1%/2% and 5%/0%. Spot is 100. Both payoff signs give 48 contracts. The scenario grid uses 65,536 production paths per contract.
2. Pair calls and puts on identical shocks. Their simulated difference equals the sampled discounted stock less discounted strike. With N antithetic paths, the standard error of this parity residual is 2A sinh(σ²T/2) / √N. Report the standardized residual separately from the deterministic parity checks.
3. Run 512 independent replications per contract, estimator and budget by default. The three contracts are the one-year 100-strike call at 20% volatility and 5% rate, a six-month 90-strike put at 30% volatility with −1% rate and 2% yield, and a two-year 110-strike call at 35% volatility with 3% rate and 6% yield. Spot is 100 in each case. The three budgets are 1,024, 4,096 and 16,384 production paths. Methods share trial seeds for comparison. Separate trial seeds and independent pilot streams come from NumPy SeedSequence.
4. Estimate the plain method with N independent normals. For the paired methods average payoffs at Z and −Z before estimating standard errors. N paths yield N/2 independent observations. The controlled method fits a separate regression coefficient for price, Delta and Vega on 1,024 independent pilot pairs. Subtract the fitted coefficient times the centered discounted stock in production. Chunked moment updates bound memory.
5. Compute bias, RMSE, empirical standard deviation, mean reported standard error and empirical coverage. A nominal 95% interval uses a Student-t critical value with independent-observation degrees of freedom. This is an approximation for skewed payoff distributions. A Wilson interval describes uncertainty in observed coverage. A stochastic sample with zero observed variation or no positive price payoffs receives an unresolved flag and no price interval. Unresolved intervals count as coverage misses.
6. Compare estimator sample variances across replications. The cost-adjusted variance ratio multiplies the raw ratio by N/(N + pilot paths). It measures path efficiency. Runtime also depends on normal generation, memory traffic and hardware.
7. Evaluate 20 gates, including price bounds, parity, implied-volatility recovery, Greek errors, the finest tree and nine fine-to-coarse RMSE ratios. The RMSE limit is 0.85 across a 16× path increase. The expected asymptotic ratio is 0.25. The 27 grid cells are descriptive. The independent coverage check has its own acceptance criterion.
8. For full validation the CLI always runs the separate 10,000-trial check. The `--repetitions` argument controls only the grid. Use `--smoke` for a quick CLI check that explicitly skips calibration.

## Evidence and replay

| File | Purpose |
| --- | --- |
| `report.html` | Offline tables of estimation error, interval coverage, tree convergence, Greeks and validation outcomes. |
| `scenarios.csv` | Complete inputs, call/put bounds, parity residuals, implied volatility, analytic and simulated prices and Greeks. |
| `tree.csv`, `bumps.csv` | Signed errors by adjacent tree depth and finite-difference bump size. |
| `trials.csv`, `summary.csv` | Trial seeds, independent observation counts, pilot costs, intervals, errors and all 27 aggregate comparisons. Preserve the full integer seed when importing CSV. |
| `calibration.csv`, `calibration.json` | Independent trial records and coverage diagnostics, including miss direction, empirical spread, RMS estimated standard error, Wilson limits and the pass decision. Full v1.1.0 runs only. |
| `checks.json`, `manifest.json` | Measured values and tolerances, source hashes, package versions, experiment settings and SHA-256 for each result file. |

The verifier accepts both the original schema and the new full and smoke runs. It checks hashes and seed assignments, rebuilds price intervals from pair counts and standard errors, and recomputes bias, RMSE and coverage. It also checks the Wilson bounds against the calibration tolerance on full runs. The hosted archive also includes a separate JSON quote, the release image digest and the tagged source revision. Numerical comparisons across platforms should use tolerances.

## Cloud operations and release process

Open [Hosted pricing validation](https://github.com/heytt-satra/optionlab-validation/actions/workflows/validate.yml), select **Run workflow**, use **main** for the workflow and choose the release, replication count and seed. GitHub-hosted Ubuntu runners pull the versioned container by digest, execute the isolated job and retain its artifacts for 30 days. The compute ends with the job. The same workflow accepts a prior release for rollback.

```sh
gh workflow run validate.yml --ref main -f release=v1.1.0 -f repetitions=512 -f seed=17
gh run list --workflow validate.yml
gh run download RUN_ID --dir runs/cloud
```

For a Linux or WSL Docker run from the checkout, build the runtime and use the same runner script as CI.

```sh
docker build --target runtime -t optionlab:local .
bash ops/run.sh optionlab:local runs-local 512 17
```

A push or pull request starts regression checks. Release tags matching `vX.Y.Z` must match the version in `pyproject.toml`. The delivery job tests the runtime, publishes the GHCR image with a software bill of materials and build provenance, pulls by digest, repeats the offline smoke run and extracts the wheel from that image. The job publishes the wheel, image receipt and checksums to GitHub Releases. Registry authentication uses the scoped GitHub job token. Local pulls from the private registry require package read access.

A nonzero validation exit requires inspecting the failed checks and preserving that run's seed. Reproduce it before changing tolerances. Use a new output directory for retries. Release workflows and the run script live in [GitHub Actions](.github/workflows) and [ops/run.sh](ops/run.sh).

## Technology inventory

| Layer | Tools |
| --- | --- |
| Modeling | Python, NumPy, SciPy special functions, distributions and root finding |
| Independent verification | QuantLib Python bindings, pytest, NumPy testing, Ruff |
| Experiment records | Python dataclasses, argparse, CSV, JSON, HTML, SHA-256 |
| Packaging and delivery | setuptools, pip, uv, Git, Docker, Buildx, GitHub Actions, GHCR and GitHub Releases |

Explore [pricing](src/optionlab/pricing.py), [bump conventions](src/optionlab/differences.py), [simulation](src/optionlab/simulation.py), [experiment definitions](src/optionlab/experiments.py) and the [CLI](src/optionlab/cli.py).
