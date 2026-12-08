"""Turn a JSON result into a Markdown conformance report with error-vs-timestep plots."""
from __future__ import annotations

from pathlib import Path

from .cases import CASES

REPO = "https://github.com/rkparikh77/simbreak/blob/main"
STYLE = {"Euler": ("o", "-"), "implicit": ("s", "--"), "implicitfast": ("^", ":"), "RK4": ("D", "-")}


def _num(x, fmt="{:.3e}"):
    return "n/a" if x is None else fmt.format(x)


def _verdict(r):
    if r["passed"] is None:
        return "report only"
    return "within" if r["passed"] else ("diverged" if r["measured"] is None else "outside")


def _setting(r):
    h = "" if r["timestep"] is None else f", h = {r['timestep'] * 1e3:g} ms"
    v = f", {r['variant']}" if r["variant"] else ""
    return f"{r['integrator']}{h}{v}"


def plot_case(case, rows, path) -> bool:
    """Log-log error against timestep for the case's main variant, one line per integrator."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker

    main = case.sweep[0].variant
    lines = {}
    for r in rows:
        if r["variant"] == main and r["timestep"] and r["error"]:
            lines.setdefault(r["integrator"], []).append((r["timestep"], r["error"]))
    lines = {k: sorted(v) for k, v in lines.items() if len(v) >= 2}
    if not lines:
        return False
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    for integ, pts in lines.items():
        marker, ls = STYLE[integ]
        ax.loglog([p[0] for p in pts], [p[1] for p in pts], marker=marker, linestyle=ls,
                  label=integ, markersize=5, fillstyle="none")
    if case.tolerance:
        ax.axhline(case.tolerance, color="gray", linewidth=0.8, linestyle="-.", label="tolerance")
    ax.set_xlabel("timestep h [s]")
    ax.set_ylabel("relative error" if any(r["analytic"] for r in rows) else "error (normalised drift)")
    ax.set_title(case.title + (f" ({main})" if main else ""), fontsize=9)
    ax.grid(True, which="both", linewidth=0.3)
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())  # minor labels overlap
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


def write(result: dict, out) -> str:
    out = Path(out)
    plots = out.parent / "plots"
    plots.mkdir(parents=True, exist_ok=True)
    by_case = {}
    for r in result["rows"]:
        by_case.setdefault(r["case"], []).append(r)

    L = ["# simbreak conformance report", "",
         f"Engine: {result['engine']} {result['engine_version']}. simbreak {result['simbreak']}, "
         f"Python {result['python']}, {result['date']}. Simulation only.", "",
         "Relative error is `|measured - analytic| / |analytic|`; when the analytic value is 0 the "
         "measured value is already a normalised drift. \"Analytic\" for a contact case is the "
         "prediction of MuJoCo's documented soft-contact model, and the quantity column says what "
         "rigid-body physics would give. \"Result\" says whether the error is within the case's "
         "tolerance; outside does not mean MuJoCo departs from its documentation.", "",
         "## Summary at the recommended setting", "",
         "| Case | Quantity | Setting | Measured | Analytic | Error | Tolerance | Result |",
         "|---|---|---|---|---|---|---|---|"]
    for name, rows in by_case.items():
        c = CASES[name]
        for r in rows:
            if r["recommended"]:
                L.append(f"| [{name}](#{name}) | {c.quantity} | {_setting(r)} | "
                         f"{_num(r['measured'], '{:.9g}')} | {_num(r['analytic'], '{:.9g}')} | "
                         f"{_num(r['error'])} | {_num(r['tolerance'], '{:g}')} | {_verdict(r)} |")
    n_fail = sum(1 for r in result["rows"] if r["passed"] is False)
    n_scored = sum(1 for r in result["rows"] if r["passed"] is not None)
    L += ["", f"Across every swept setting: {n_scored - n_fail} of {n_scored} scored rows are within "
              f"tolerance, {n_fail} are outside. The sweep includes coarse timesteps, first-order "
              "integrators and starved solvers on purpose: a row outside tolerance shows where a "
              "setting stops meeting a tolerance that was chosen for the recommended setting. It "
              "is not a defect report.", "",
          "## Measured convergence orders", "",
          "Slope of log(error) against log(timestep), from points above the round-off floor 1e-11. "
          "The +/- is the 95% t-interval of the regression slope over the points used: the runs are "
          "deterministic, so it measures how straight the line is, not sampling noise. A wide "
          "interval means the slope is not a clean asymptotic order over the swept steps.",
          "",
          "| Case | Variant | Integrator | Measured order | +/- | Points | Theory | Band | In band |",
          "|---|---|---|---|---|---|---|---|---|"]
    for o in result["orders"]:
        band = f"{o['low']:g} to {o['high']:g}" if "theory" in o else ""
        ok = {True: "yes", False: "NO", None: ""}[o.get("within_band")]
        L.append(f"| {o['case']} | {o['variant']} | {o['integrator']} | {_num(o['order'], '{:.2f}')} | "
                 f"{_num(o.get('ci95_halfwidth'), '{:.2f}')} | {o.get('points', '')} | "
                 f"{o.get('theory', '')} | {band} | {ok} |")
    for name, rows in by_case.items():
        c = CASES[name]
        L += ["", f"## {name}", "", f"**{c.title}.** Quantity: {c.quantity}. Model: "
              f"[`{c.model}`]({REPO}/src/simbreak/models/{c.model}). Derivation: "
              f"[{c.derivation}]({REPO}/docs/DERIVATIONS.md). Tolerance: {_num(c.tolerance, '{:g}')}."]
        if c.by_design:
            L.append(f"Departures from rigid-body physics here are a design choice of MuJoCo: see "
                     f"the MuJoCo documentation, {c.by_design}.")
        if plot_case(c, rows, plots / f"{name}.png"):
            L += ["", f"![{name}](plots/{name}.png)"]
        L += ["", "| Variant | Integrator | h [ms] | Measured | Analytic | Error | Result | Notes |",
              "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            notes = "; ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}"
                              for k, v in r["extra"].items() if not isinstance(v, list))
            h = "n/a" if r["timestep"] is None else f"{r['timestep'] * 1e3:g}"
            L.append(f"| {r['variant']} | {r['integrator']} | {h} | {_num(r['measured'], '{:.9g}')} | "
                     f"{_num(r['analytic'], '{:.9g}')} | {_num(r['error'])} | {_verdict(r)} | {notes} |")
    text = "\n".join(L) + "\n"
    out.write_text(text)
    return text
