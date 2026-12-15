# OptionLab

A reproducible validation lab for European vanilla options under constant volatility, continuously compounded rates and a continuous dividend yield. All prices are per unit of the underlying. All experiment inputs are synthetic.

## Build journal

1. Establish the pricing contract, package metadata and independent reference dependency. Time is in years. Rates and volatility are decimal fractions. Vega measures a unit change in volatility.
2. Implement discounted parity and bounds, tail-stable Black–Scholes–Merton pricing, analytic Delta, Gamma and Vega, bracketed implied volatility, a CRR terminal-tail engine and an independent rollback path. Define the shared spot and volatility bumps.
3. Implement exact risk-neutral terminal sampling, pair-level uncertainty, an independent control-variate pilot and common random numbers for bumped Greeks. Cross-check the analytic engine against QuantLib and compare both tree implementations.
4. Add a JSON quote CLI, 48-contract grid, adjacent-step tree study, bump sweep and independent replication study with Wilson coverage intervals. Save raw trials and an offline report in a new directory, then verify checksums and reconcile summaries.
5. Build a non-root Linux image with pinned dependencies. Run regression tests in a separate build stage, smoke-test the installed CLI on a read-only filesystem and publish the wheel, image digest, provenance and SBOM. The hosted job pulls by digest and preserves the evidence.
6. Check put–call parity against the actual simulated stock and its analytic sampling error. Exercise missing-trial detection, test bump sensitivity and add a side-by-side Greek comparison to the HTML report.
