"""Run cases and write the JSON result."""
from __future__ import annotations

import json
import math
import platform
import time
from datetime import date

import mujoco

from . import __version__
from .case import measured_orders, run_case
from .cases import CASES


def _clean(x):
    """JSON has no inf/NaN: store them as None (the row's `passed` is already False)."""
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if hasattr(x, "item"):
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def run(names=None, log=print) -> dict:
    names = list(CASES) if not names else names
    rows, t0 = [], time.time()
    mujoco.set_mju_user_warning(lambda msg: None)  # divergence shows up as a failed row instead
    try:
        for name in names:
            t = time.time()
            rows += run_case(CASES[name])
            log(f"{name}: {time.time() - t:.1f} s")
    finally:
        mujoco.set_mju_user_warning(None)
    orders = measured_orders(rows)
    for o in orders:
        band = CASES[o["case"]].orders.get(o["integrator"])
        if band and o["variant"] == CASES[o["case"]].sweep[0].variant:
            o["theory"], o["low"], o["high"] = band
            o["within_band"] = o["order"] is not None and band[1] <= o["order"] <= band[2]
    return _clean({
        "simbreak": __version__, "engine": "mujoco", "engine_version": mujoco.__version__,
        "python": platform.python_version(), "platform": platform.platform(),
        "date": date.today().isoformat(), "seconds": round(time.time() - t0, 1),
        "rows": rows, "orders": orders,
    })


def save(result: dict, path):
    with open(path, "w") as f:
        json.dump(result, f, indent=1)
