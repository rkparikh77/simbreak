"""Print the numbers quoted in README.md and docs/NOTE.md from results/results.json.

    simbreak run && python scripts/headline.py
"""
import json
import sys

R = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "results/results.json"))
rows = R["rows"]


def find(case, integrator=None, h=None, variant=None):
    out = [r for r in rows if r["case"] == case and (integrator is None or r["integrator"] == integrator)
           and (h is None or r["timestep"] == h) and (variant is None or r["variant"] == variant)]
    assert out, (case, integrator, h, variant)
    return out


def show(label, r, keys=()):
    f = lambda x: "n/a" if x is None else f"{x:.6g}"
    extra = "  ".join(f"{k}={f(r['extra'].get(k)) if not isinstance(r['extra'].get(k), int) else r['extra'].get(k)}" for k in keys)
    print(f"{label:58s} measured {f(r['measured']):>12s}  analytic {f(r['analytic']):>12s}  "
          f"error {f(r['error']):>10s}  {extra}")


print(f"mujoco {R['engine_version']}, python {R['python']}, {R['date']}, {len(rows)} rows, {R['seconds']} s\n")
rec = [r for r in rows if r["recommended"]]
scored = [r for r in rec if r["passed"] is not None]
print(f"recommended setting: {sum(r['passed'] for r in scored)} of {len(scored)} scored cases pass; "
      f"failing: {[r['case'] for r in scored if not r['passed']]}")
allscored = [r for r in rows if r["passed"] is not None]
print(f"all swept settings: {sum(r['passed'] for r in allscored)} of {len(allscored)} scored rows pass\n")

print("-- exact to round-off")
for case, integ in [("projectile", "RK4"), ("free_linear_momentum", "Euler"), ("collision_momentum", "Euler"),
                    ("sliding_normal_force", "implicitfast"), ("rest_penetration", "implicitfast")]:
    worst = max(find(case, integ), key=lambda r: r["error"])
    show(f"{case} [{integ}], worst over sweep", worst)
r = find("projectile", "Euler", 1e-3)[0]
show("projectile [Euler, 1 ms]", r, ("height_error_m", "euler_prediction_m"))

print("\n-- recommended setting, every case")
for r in rec:
    show(f"{r['case']} [{r['integrator']}]", r)

print("\n-- first order: Euler family at h = 1 ms")
for case in ("pendulum_state", "pendulum_energy", "pendulum_period", "double_pendulum_state", "double_pendulum_energy",
             "free_angular_momentum", "free_kinetic_energy", "spring_frequency", "spring_decay", "intermediate_axis"):
    for integ in ("Euler", "implicitfast", "implicit"):
        show(f"{case} [{integ}, 1 ms]", find(case, integ, 1e-3, "")[0])

print("\n-- convergence orders (main variant)")
for o in R["orders"]:
    if "theory" in o or o["case"] in ("symmetric_top", "projectile", "intermediate_axis") or o["variant"] in ("T = 1 s", "T = 1.5 s", "T = 2.5 s", "c=0 (undamped)", "theta0=0.1"):
        order = "n/a" if o["order"] is None else f"{o['order']:.2f} +/- {o['ci95_halfwidth']:.2f} ({o['points']} points)"
        print(f"{o['case']:24s} {o['variant']:16s} {o['integrator']:12s} order {order:>26s}  "
              f"theory {o.get('theory', '')}  in band {o.get('within_band', '')}")
for r in sorted(find("pendulum_period", "RK4", variant="") + find("double_pendulum_state", "RK4", variant="")
                + find("double_pendulum_energy", "RK4", variant=""), key=lambda r: (r["case"], -r["timestep"])):
    print(f"   {r['case']:24s} RK4 h = {r['timestep'] * 1e3:5.2f} ms  signed error {r['measured'] - r['analytic']:+.3e}")
print("signed relative RK4 period error (measured - analytic) / analytic, amplitude 2 rad:")
for r in sorted(find("pendulum_period", "RK4", variant=""), key=lambda r: -r["timestep"]):
    print(f"   h = {r['timestep'] * 1e3:5.2f} ms  {(r['measured'] - r['analytic']) / r['analytic']:+.3e}")

print("\n-- pendulum energy over 100 periods")
for integ, h in (("Euler", 4e-3), ("Euler", 1e-3), ("RK4", 4e-2), ("RK4", 1e-3)):
    show(f"pendulum_energy [{integ}, {h * 1e3:g} ms]", find("pendulum_energy", integ, h)[0], ("final", "late_over_early"))

print("\n-- stability boundaries")
for r in find("spring_stability"):
    show(f"spring_stability [{r['integrator']}, {r['variant']}]", r)

print("\n-- friction")
for case, keys in (("incline_threshold", ()),
                   ("incline_acceleration", ("max_height_above_surface_m", "least_squares_error",
                                             "fraction_of_steps_without_contact")),
                   ("incline_creep", ()), ("sliding_normal_force", ("weight_N",)),
                   ("sliding_contact_loss", ("speed_over_contact_loss_speed",)),
                   ("sliding_stop", ("max_lift_m",)), ("rolling", ())):
    for r in find(case, "implicitfast", 1e-3):
        show(f"{case} [{r['variant']}]", r, keys)

acc = find("incline_acceleration")
print(f"incline_acceleration, all {len(acc)} rows: end-point error {min(r['error'] for r in acc):.4f} to "
      f"{max(r['error'] for r in acc):.4f}; least-squares error "
      f"{min(r['extra']['least_squares_error'] for r in acc):.4f} to {max(r['extra']['least_squares_error'] for r in acc):.4f}; "
      f"steps without contact {min(r['extra']['fraction_of_steps_without_contact'] for r in acc):.2f} to "
      f"{max(r['extra']['fraction_of_steps_without_contact'] for r in acc):.2f}")

dflt = [r for r in acc if "solref" not in r["variant"]]
print(f"   of which default solref (0.02, 1), {len(dflt)} rows: steps without contact "
      f"{min(r['extra']['fraction_of_steps_without_contact'] for r in dflt):.2f} to "
      f"{max(r['extra']['fraction_of_steps_without_contact'] for r in dflt):.2f}; least-squares error up to "
      f"{max(r['extra']['least_squares_error'] for r in dflt):.4f}; end-point error "
      f"{min(r['error'] for r in dflt):.4f} to {max(r['error'] for r in dflt):.4f}")

print("\n-- bounce, resting contact, collision")
for r in find("bounce"):
    if r["integrator"] == "implicitfast":
        show(f"bounce [{r['variant']}, {r['timestep'] * 1e3:g} ms]", r, ("contact_steps", "energy_lost_fraction"))
for r in find("rest_penetration", "implicitfast") + find("rest_box"):
    show(f"{r['case']} [{r['variant']}, {r['timestep'] * 1e3:g} ms]", r, ("ratio_to_single_contact",) if r["case"] == "rest_box" else ())
for h in (4e-3, 1e-3, 2.5e-4):
    show(f"collision_velocity [implicitfast, {h * 1e3:g} ms]", find("collision_velocity", "implicitfast", h)[0])

print("\n-- stack of five boxes, 10 s")
for r in find("stack"):
    show(f"stack [{r['integrator']}, {r['timestep'] * 1e3:g} ms, {r['variant']}]", r, ("collapse_time_s", "sag_m"))

print("\n-- chaos")
for r in find("chaos_lyapunov"):
    show(f"chaos_lyapunov [{r['integrator']}]", r, ("ci95_halfwidth", "paired_ratio_mean", "paired_ratio_ci95_halfwidth"))
for r in find("chaos_horizon"):
    show(f"chaos_horizon [{r['integrator']}, {r['timestep'] * 1e3:g} ms]", r)
