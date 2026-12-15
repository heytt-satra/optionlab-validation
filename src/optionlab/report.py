"""Portable, offline single-file experiment report."""

from html import escape


def table(headers, rows):
    head = "".join(f"<th>{escape(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>" for row in rows)
    return (
        f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def render(config, scenarios, trees, summaries, checks, audit):
    budget = max(config["budgets"])
    finest = [r for r in summaries if r["paths"] == budget]
    reference = [r for r in summaries if r["case"] == "ATM call"]
    ok = sum(c["passed"] for c in checks)
    result = "Passed" if ok == len(checks) and (audit is None or audit["passed"]) else "Review required"
    calibration = "<p>Smoke run only. Independent interval calibration was skipped.</p>"
    if audit:
        verdict = "Pass" if audit["passed"] else "Review required"
        calibration = f"""<h2>Independent coverage check · {verdict}</h2>
        <p>The controlled at-the-money call covered the analytic price in
        <b>{audit["hits"]:,} of {audit["repetitions"]:,} trials ({audit["coverage"]:.2%})</b>.
        The 95% Wilson interval for coverage was {audit["coverage_low"]:.2%}–{audit["coverage_high"]:.2%}.
        The check requires the entire interval to fall between 94% and 96%.</p>
        <p>Each trial used 8,192 production pairs and 1,024 independent pilot pairs.
        The empirical standard deviation was {audit["empirical_sd"]:.6f} and the root mean square
        of the estimated standard errors was {audit["rms_se"]:.6f}. Intervals below the price
        numbered {audit["below"]}, with {audit["above"]} above it and {audit["unresolved"]} unresolved.
        The grid below uses a separate random stream.</p>"""
    sections = [
        f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>OptionLab · European pricing validation</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f5f0;color:#162e37;font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1120px;margin:auto;padding:42px 4vw 72px}}header{{border-top:5px solid #136e63;padding-top:18px}}
h1{{font:normal clamp(36px,5vw,61px)/1.07 Georgia,serif;letter-spacing:-1.4px;margin:24px 0 18px}}
h2{{font:normal 29px Georgia,serif;margin:38px 0 12px}}p{{max-width:80ch}}.label{{letter-spacing:2px;color:#136e63;font-size:12px;font-weight:700}}
.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;white-space:nowrap;background:white;font-size:14px;font-variant-numeric:tabular-nums}}
th,td{{text-align:right;padding:10px 12px;border-bottom:1px solid #dde4df}}th{{background:#183d45;color:white;font-size:12px}}
th:first-child,td:first-child{{text-align:left}}tr:nth-child(even){{background:#eef3f0}}
b{{color:#07665b}}@media print{{main{{padding:0}}body{{background:white}}th,td{{font-size:10px;padding:5px}}tr,h2{{break-inside:avoid}}h2{{break-after:avoid}}}}
</style><main><header><div class="label">OPTIONLAB &nbsp; / &nbsp; EUROPEAN VANILLAS</div>
<h1>Pricing validation</h1><p><b>{result} · {ok} of {len(checks)} checks</b> &nbsp; {len(scenarios)} contracts · {config["repetitions"]} replications per cell · seed {config["seed"]}</p></header>
{calibration}
<h2>Monte Carlo at {budget:,} production paths</h2>
<p>RMSE measures price error across independent replications. Coverage is the share of nominal 95% intervals containing the analytic value. The range beside coverage is a 95% Wilson interval for that share.</p>"""
    ]
    sections.append(
        table(
            ["Case", "Estimator", "RMSE", "Mean SE", "Coverage", "Wilson interval", "Variance ratio"],
            [
                (
                    r["case"],
                    r["method"],
                    f"{r['rmse']:.5f}",
                    f"{r['mean_se']:.5f}",
                    f"{r['coverage']:.1%}",
                    f"{r['coverage_low']:.1%} – {r['coverage_high']:.1%}",
                    f"{r['variance_ratio']:.2f}×",
                )
                for r in finest
            ],
        )
    )
    sections.append("""<p>Variance ratio divides plain sample variance by estimator variance. The controlled estimator uses 2,048 additional pilot paths. The CSV includes a path-cost adjustment. Near-zero errors in a single run can be accidental.</p>
<h2>At-the-money call convergence</h2><p>Spot and strike 100, one year, rate 5%, dividend yield 0%, volatility 20%. Prices and errors are per unit.</p>""")
    sections.append(
        table(
            ["Production paths", "Estimator", "Bias", "RMSE", "Empirical SD", "Cost-adjusted ratio"],
            [
                (
                    f"{r['paths']:,}",
                    r["method"],
                    f"{r['bias']:+.5f}",
                    f"{r['rmse']:.5f}",
                    f"{r['empirical_sd']:.5f}",
                    f"{r['cost_adjusted_ratio']:.2f}×",
                )
                for r in reference
            ],
        )
    )
    sections.append(
        "<h2>Tree convergence</h2><p>Signed errors alternate with the strike’s position on the lattice. Each row pairs step counts n and n + 1.</p>"
    )
    sections.append(
        table(
            ["Steps n", "CRR price", "Error at n", "Error at n + 1", "Average error"],
            [
                (
                    r["steps"],
                    f"{r['even']:.7f}",
                    f"{r['even_error']:+.7f}",
                    f"{r['odd_error']:+.7f}",
                    f"{r['adjacent_avg_error']:+.7f}",
                )
                for r in trees
                if r["case"] == "ATM call"
            ],
        )
    )
    sections.append(
        "<h2>Delta and Vega across maturities</h2><p>Spot and strike 100, rate 5%, dividend yield 0%. Each simulation uses 65,536 antithetic paths. Vega is per unit of volatility. Divide by 100 for a one-point change.</p>"
    )
    sections.append(
        table(
            [
                "Contract",
                "Years",
                "Volatility",
                "Exact Δ",
                "Bumped Δ",
                "MC Δ",
                "Exact Vega",
                "Bumped Vega",
                "MC Vega",
            ],
            [
                (
                    r["kind"].title(),
                    r["years"],
                    f"{r['vol']:.0%}",
                    *[
                        f"{r[k]:.6f}"
                        for k in (
                            "analytic_delta",
                            "fd_delta",
                            "mc_delta_value",
                            "analytic_vega",
                            "fd_vega",
                            "mc_vega_value",
                        )
                    ],
                )
                for r in scenarios
                if r["strike"] == 100 and r["rate"] == 0.05
            ],
        )
    )
    sections.append("<h2>Validation checks</h2>")
    sections.append(
        table(
            ["Diagnostic", "Observed", "Limit", "Outcome"],
            [
                (
                    r["check"],
                    f"{r['observed']:.5g}",
                    f"{r['maximum']:.5g}",
                    "Pass" if r["passed"] else "Review",
                )
                for r in checks
            ],
        )
    )
    sections.append(
        """<p>All contracts use synthetic parameters and a constant-volatility lognormal model. Statistical intervals describe simulation noise conditional on model inputs. See scenarios.csv for each contract’s Delta, Vega and uncertainty.</p></main></html>"""
    )
    return "".join(sections)
