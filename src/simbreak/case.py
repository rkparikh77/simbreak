"""The engine-neutral part of the suite: what a test case is and how it is scored.

A Case knows its analytic prediction, its tolerance and the settings to sweep. The only
engine-specific part is ``measure``, a dict from engine name to a function that runs that engine.
Adding a second engine means adding one model file and one measure function per case.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np

INTEGRATORS = ("Euler", "implicit", "implicitfast", "RK4")
EULER_FAMILY = ("Euler", "implicit", "implicitfast")
TIMESTEPS = (4e-3, 2e-3, 1e-3, 5e-4, 2.5e-4)
# RK4 reaches round-off at the steps above, so its order is fitted with coarser steps as well.
# These divide the fixed end times (1, 2 and 5 s) exactly.
RK4_COARSE = (4e-2, 2e-2, 1e-2, 5e-3, 2.5e-3)
ROUNDOFF_FLOOR = 1e-11  # errors below this are not used in order fits


@dataclass(frozen=True)
class Setting:
    integrator: str = "RK4"
    timestep: Optional[float] = 1e-3  # None when the timestep is the thing being measured
    variant: str = ""  # case-specific label
    params: tuple = ()  # case-specific (key, value) pairs

    def get(self, key, default=None):
        return dict(self.params).get(key, default)


def grid(integrators=INTEGRATORS, timesteps=TIMESTEPS, variant="", **params):
    p = tuple(sorted(params.items()))
    return [Setting(i, h, variant, p) for i in integrators
            for h in ((RK4_COARSE + timesteps) if i == "RK4" and timesteps is TIMESTEPS else timesteps)]


@dataclass
class Case:
    name: str
    title: str
    quantity: str  # what is measured, with units
    model: str  # MJCF file in simbreak/models
    derivation: str  # section of docs/DERIVATIONS.md
    recommended: Setting
    sweep: list
    analytic: Callable[[Setting], Optional[float]]  # None = no closed form (report only)
    measure: dict  # engine name -> callable(Setting) -> float | (float, dict of extras)
    tolerance: Optional[float] = None  # allowed relative error; None = report only
    orders: dict = field(default_factory=dict)  # integrator -> (theory, low, high)
    by_design: str = ""  # MuJoCo documentation section, when a departure is a design choice


def relative_error(measured: float, analytic: Optional[float]) -> Optional[float]:
    """|measured - analytic| / |analytic|. When analytic is 0 the measured value is itself the
    error (cases with a conserved quantity return an already normalised drift)."""
    if analytic is None:
        return None
    if not math.isfinite(measured):
        return math.inf  # the run diverged
    return abs(measured - analytic) / abs(analytic) if analytic != 0 else abs(measured)


def run_setting(case: Case, s: Setting, engine: str = "mujoco") -> dict:
    out = case.measure[engine](s)
    measured, extra = out if isinstance(out, tuple) else (out, {})
    analytic = case.analytic(s)
    err = relative_error(measured, analytic)
    return {
        "case": case.name, "variant": s.variant, "integrator": s.integrator,
        "timestep": s.timestep, "measured": measured, "analytic": analytic, "error": err,
        "tolerance": case.tolerance,
        "passed": None if err is None or case.tolerance is None else bool(err <= case.tolerance),
        "recommended": s == case.recommended, "extra": extra,
    }


def run_case(case: Case, engine: str = "mujoco", settings=None) -> list:
    settings = list(case.sweep if settings is None else settings)
    if case.recommended not in settings:
        settings.append(case.recommended)
    return [run_setting(case, s, engine) for s in settings]


def fit_order(timesteps, errors, floor=ROUNDOFF_FLOOR, interval=False):
    """Least-squares slope of log(error) against log(timestep), using points above the floor.
    With interval=True returns (slope, 95% half-width, points used); the half-width is the
    t-interval of the regression slope (one degree of freedom, so wide, with 3 points). It measures how straight the line is (curvature from
    higher-order terms widens it); the runs themselves are deterministic."""
    h, e = np.asarray(timesteps, float), np.asarray(errors, float)
    keep = np.isfinite(e) & (e > floor)
    n = int(keep.sum())
    if n < 3:
        return (None, None, n) if interval else None
    x, y = np.log(h[keep]), np.log(e[keep])
    slope, icpt = np.polyfit(x, y, 1)
    if not interval:
        return float(slope)
    from scipy.stats import t
    se = np.sqrt(np.sum((y - slope * x - icpt) ** 2) / (n - 2) / np.sum((x - x.mean()) ** 2))
    return float(slope), float(t.ppf(0.975, n - 2) * se), n


def measured_orders(rows: list) -> list:
    """One fitted order per (case, variant, integrator) that has at least 3 usable timesteps."""
    groups = {}
    for r in rows:
        if r["error"] is not None and r["timestep"] is not None:
            groups.setdefault((r["case"], r["variant"], r["integrator"]), []).append(r)
    out = []
    for (case, variant, integ), rs in groups.items():
        if len({r["timestep"] for r in rs}) < 3:
            continue
        order, half, n = fit_order([r["timestep"] for r in rs], [r["error"] for r in rs], interval=True)
        out.append({"case": case, "variant": variant, "integrator": integ, "order": order,
                    "ci95_halfwidth": half, "points": n})
    return out
