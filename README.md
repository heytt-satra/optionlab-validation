# OptionLab

A reproducible validation lab for European vanilla options under constant volatility, continuously compounded rates and a continuous dividend yield. All prices are per unit of the underlying. All experiment inputs are synthetic.

## Build journal

1. Establish the pricing contract, package metadata and independent reference dependency. Time is in years. Rates and volatility are decimal fractions. Vega measures a unit change in volatility.
2. Implement discounted parity and bounds, tail-stable Black–Scholes–Merton pricing, analytic Delta, Gamma and Vega, bracketed implied volatility, a CRR terminal-tail engine and an independent rollback path. Define the shared spot and volatility bumps.
