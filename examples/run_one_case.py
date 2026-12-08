"""Run one conformance case from Python and print error against timestep.

    python examples/run_one_case.py
"""
from simbreak import CASES, measured_orders, run_case

case = CASES["pendulum_period"]
rows = run_case(case)
print(case.title, "-", case.quantity)
for r in rows:
    if not r["variant"]:
        print(f"  {r['integrator']:12s} h = {r['timestep'] * 1e3:5.2f} ms   "
              f"measured {r['measured']:.12f}   analytic {r['analytic']:.12f}   error {r['error']:.2e}")
for o in measured_orders(rows):
    if o["order"] is not None:
        print(f"  fitted slope, {o['integrator']}{' (' + o['variant'] + ')' if o['variant'] else ''}: "
              f"{o['order']:.2f} +/- {o['ci95_halfwidth']:.2f} over {o['points']} points")
