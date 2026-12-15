from dataclasses import dataclass, replace
from math import isfinite

from .pricing import Option, black_scholes


@dataclass(frozen=True)
class Bumps:
    spot_fraction: float = 1e-3
    vol_points: float = 1e-4

    def __post_init__(self):
        if not 0 < self.spot_fraction < 1 or not 0 < self.vol_points or not isfinite(self.vol_points):
            raise ValueError("spot fraction must lie in (0,1) and volatility bump must be positive")

    def stencil(self, o: Option):
        ds = o.spot * self.spot_fraction
        dv = self.vol_points
        if o.spot + ds == o.spot or o.vol + dv == o.vol:
            raise ValueError("bump is below floating point resolution")
        up = replace(o, spot=o.spot + ds)
        down = replace(o, spot=o.spot - ds)
        higher = replace(o, vol=o.vol + dv)
        if o.vol >= dv:
            return up, down, higher, replace(o, vol=o.vol - dv), 2 * ds, 2 * dv
        return up, down, higher, o, 2 * ds, dv


def finite_difference(o: Option, bumps=Bumps(), price=black_scholes) -> tuple[float, float]:
    up, down, higher, lower, ds, dv = bumps.stencil(o)
    return (price(up) - price(down)) / ds, (price(higher) - price(lower)) / dv
