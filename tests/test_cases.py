"""MuJoCo against the closed forms. Every test here runs the simulator."""
import json

import mujoco
import numpy as np
import pytest

from simbreak import CASES, analytic as an, measured_orders, run_case, run_setting
from simbreak.case import EULER_FAMILY, Setting
from simbreak.cases import chaos, contact, smooth
from simbreak.mj import load

# Cases that do NOT meet their predeclared tolerance at the recommended setting. Each is a
# documented departure (docs/NOTE.md); the test asserts the departure is still there, so the note
# and the engine cannot drift apart silently.
KNOWN_DEPARTURES = {
    "incline_acceleration": "a sliding point contact hops (D8), so a 0.5 s window is off by 1-9%",
}
SCORED = [n for n, c in CASES.items() if c.tolerance is not None]
# Version difference, verified on exactly two releases (docs/POSSIBLE_ISSUES.md, item 2): under
# MuJoCo 3.17.0, which is what pip installs on Python 3.10, RK4 conserves the angular momentum of
# a free body at order 2; under 4.1.0 at order 4. The major version is used as the switch.
RK4_FREE_BODY_SECOND_ORDER = int(mujoco.__version__.split(".")[0]) < 4


@pytest.fixture(scope="module", autouse=True)
def quiet_divergence():
    mujoco.set_mju_user_warning(lambda msg: None)
    yield
    mujoco.set_mju_user_warning(None)


@pytest.mark.parametrize("name", SCORED)
def test_meets_tolerance_at_recommended_setting(name):
    r = run_setting(CASES[name], CASES[name].recommended)
    if name == "free_angular_momentum" and RK4_FREE_BODY_SECOND_ORDER:
        assert r["passed"] is False and 1e-8 < r["error"] < 1e-6
    elif name in KNOWN_DEPARTURES:
        # The error depends on the phase of the hops, so judge the 12-row main sweep, not one row.
        case = CASES[name]
        rows = run_case(case, settings=[s for s in case.sweep if s.variant == case.sweep[0].variant])
        failing = sum(not x["passed"] for x in rows)
        assert failing >= len(rows) // 2, f"{name} now mostly passes: update KNOWN_DEPARTURES and docs/NOTE.md"
        assert max(x["error"] for x in rows) < 0.15  # a bounded departure, not a blow-up
    else:
        assert r["passed"], f"{name}: error {r['error']:.3e} > tolerance {r['tolerance']:g}"


ORDER_CASES = [n for n, c in CASES.items() if c.orders]


@pytest.mark.parametrize("name", ORDER_CASES)
def test_convergence_order_within_band(name):
    case = CASES[name]
    # reduced grid to keep the suite short: steps of 1 ms and above (`simbreak run` does them all)
    main = [s for s in case.sweep if s.variant == case.sweep[0].variant and s.timestep >= 1e-3]
    orders = {o["integrator"]: o["order"] for o in measured_orders(run_case(case, settings=main))
              if o["variant"] == case.sweep[0].variant}
    for integ, (theory, low, high) in case.orders.items():
        if (name, integ) == ("free_angular_momentum", "RK4") and RK4_FREE_BODY_SECOND_ORDER:
            theory, low, high = 2, 1.7, 2.3
        assert orders[integ] is not None, f"{name}/{integ}: too few points above round-off"
        assert low <= orders[integ] <= high, f"{name}/{integ}: order {orders[integ]:.2f}, theory {theory}"


def test_models_match_constants():
    m, _ = load("pendulum.xml", Setting())
    assert m.body_mass[1] * 1.0**2 + m.body_inertia[1][1] == pytest.approx(smooth.J)
    assert m.body_mass[1] * 9.81 * abs(m.body_ipos[1][2]) == pytest.approx(smooth.MGL)
    m, d = load("double_pendulum.xml", Setting())
    # nothing in the model can dissipate or inject energy: the long-run energy results rest on this
    assert not m.dof_damping.any() and not m.dof_armature.any() and not m.dof_frictionloss.any()
    assert not m.jnt_stiffness.any() and not m.jnt_limited.any() and m.nu == 0 and m.ngeom == 0
    assert m.ntendon == 0 and m.opt.density == 0 and m.opt.viscosity == 0 and not m.opt.wind.any()
    m.opt.enableflags |= mujoco.mjtEnableBit.mjENBL_ENERGY
    smooth.dp_set(d, (0.7, -0.4, 1.3, -2.1))
    mujoco.mj_forward(m, d)  # our energy from (q, v) against MuJoCo's own bookkeeping
    assert d.energy.sum() == pytest.approx(smooth.DP.energy(smooth.dp_state(d)), rel=1e-12)
    ref = an.DoublePendulum(m.body_mass[1], abs(m.body_ipos[1][2]), m.body_inertia[1][1],
                            abs(m.body_pos[2][2]), m.body_mass[2], abs(m.body_ipos[2][2]),
                            m.body_inertia[2][1])
    assert (ref.A, ref.D, ref.C, ref.G1, ref.G2) == pytest.approx(
        (smooth.DP.A, smooth.DP.D, smooth.DP.C, smooth.DP.G1, smooth.DP.G2))
    m, _ = load("projectile.xml", Setting())
    assert list(m.body_inertia[1]) == list(smooth.I_FREE) and m.body_mass[1] == smooth.M_FREE
    m, _ = load("top.xml", Setting())
    assert tuple(m.body_inertia[1][[0, 2]]) == smooth.I_TOP
    m, _ = load("spring.xml", Setting())
    assert (m.body_mass[1], m.jnt_stiffness[0], m.dof_damping[0]) == (smooth.M_S, smooth.K_S, smooth.C_S)
    m, _ = load("point_contact.xml", Setting())
    assert m.body_mass[1] == pytest.approx(1.0) and m.geom_friction[1][0] == contact.MU
    assert tuple(m.geom_solref[1]) == contact.SOLREF and tuple(m.geom_solimp[1]) == contact.SOLIMP
    m, _ = load("collision.xml", Setting())
    assert tuple(m.body_mass[1:]) == pytest.approx((contact.M1, contact.M2))
    m, _ = load("rolling.xml", Setting())
    assert m.body_inertia[1][0] == pytest.approx(0.4 * m.body_mass[1] * 0.1**2)


# --- individual predictions (numbers refer to PREDICTIONS.md) ---------------------------------
@pytest.mark.parametrize("integrator", EULER_FAMILY)
def test_p1_projectile_euler_error_coefficient(integrator):
    _, extra = smooth._projectile_z(Setting(integrator, 1e-3))
    assert extra["height_error_m"] == pytest.approx(extra["euler_prediction_m"], rel=1e-9)
    assert abs(extra["range_error_m"]) < 1e-12


def test_p5_euler_family_identical_on_single_pendulum():
    q = [smooth._pendulum(Setting(i, 1e-3), smooth.TH0, 5.0)[1] for i in EULER_FAMILY]
    assert np.abs(q[0] - q[1]).max() < 1e-9 and np.abs(q[0] - q[2]).max() < 1e-9


def test_p7_euler_energy_bounded_rk4_energy_decays():
    _, euler = smooth._pendulum_energy(Setting("Euler", 4e-3))
    assert 0.8 < euler["late_over_early"] < 1.25  # bounded oscillation, no secular drift
    worst, rk4 = smooth._pendulum_energy(Setting("RK4", 2e-2))
    # a net loss that dominates the error. (Predicted "monotone"; it is not, step by step.)
    assert rk4["final"] < 0 and -rk4["final"] > 0.8 * worst and rk4["late_over_early"] > 2


ENSEMBLE = np.random.default_rng(1).uniform(-1.5, 1.5, size=(12, 2))  # joint angles, released from rest


def _energy_left(integrator, q0, T=80.0, h=1e-3):
    m, d = load("double_pendulum.xml", Setting(integrator, h))
    d.qpos[:] = q0
    e0 = smooth.DP.energy(smooth.dp_state(d)) + smooth.DP.G1 + smooth.DP.G2
    mujoco.mj_step(m, d, int(round(T / h)))
    e = (smooth.DP.energy(smooth.dp_state(d)) + smooth.DP.G1 + smooth.DP.G2) / e0
    return e if np.isfinite(e) else np.inf


def test_double_pendulum_long_run_energy_drift():
    """Not predicted: over 80 s at h = 1 ms the first-order integrators change the energy of an
    undamped double pendulum by tens of percent, in either direction depending on the initial
    condition, and RK4 does not (docs/NOTE.md 3.2). The motion is chaotic, so single values are
    not reproducible across platforms; the assertions are on counts over 12 initial conditions,
    with margin (measured on MuJoCo 4.1.0 and 3.17.0: Euler 12 of 12 beyond 5%, 6 up and 6 down;
    implicit 12 of 12 beyond 5%, 8 up and 4 down; RK4 within 2e-8)."""
    for integ in ("Euler", "implicit"):
        e = np.array([_energy_left(integ, q) for q in ENSEMBLE])
        assert (np.abs(e - 1) > 0.05).sum() >= 8
        assert (e > 1).sum() >= 2 and (e < 1).sum() >= 2
    assert max(abs(_energy_left("RK4", q) - 1) for q in ENSEMBLE) < 1e-6  # measured 2e-8


def test_euler_and_implicitfast_coincide_without_damping():
    """With no joint damping implicitfast has nothing to treat implicitly on this model."""
    out = []
    for i in ("Euler", "implicitfast"):
        m, d = load("double_pendulum.xml", Setting(i, 1e-3))
        smooth.dp_set(d, smooth.Y0_DP)
        mujoco.mj_step(m, d, 5000)
        out.append(smooth.dp_state(d))
    assert np.abs(out[0] - out[1]).max() < 1e-9  # measured 0 on this machine


@pytest.mark.parametrize("integrator,implicit", [("Euler", False), ("implicit", True)])
def test_mujoco_matches_documented_first_order_updates(integrator, implicit):
    """MuJoCo's Euler and implicit integrators against our own implementation of the documented
    update rules on the derived double-pendulum equations: same trajectory for 5000 steps. So the
    energy drifts of these integrators belong to the methods, not to the implementation."""
    h = 1e-3
    m, d = load("double_pendulum.xml", Setting(integrator, h))
    smooth.dp_set(d, smooth.Y0_DP)
    y = np.array(smooth.Y0_DP)
    for _ in range(5000):
        mujoco.mj_step(m, d)
        y = smooth.DP.first_order_step(y, h, implicit)
    assert np.abs(smooth.dp_state(d) - y).max() < 1e-10


def test_p9_pyramidal_threshold_depends_on_direction():
    S = contact.S
    axis = contact._threshold(S("p", cone="pyramidal"))
    diag = contact._threshold(S("p45", cone="pyramidal", direction=45.0))
    assert axis == pytest.approx(0.5, rel=5e-3)
    assert diag == pytest.approx(0.5 / np.sqrt(2), rel=5e-3)
    assert contact._threshold(S("e45", direction=45.0)) == pytest.approx(0.5, rel=5e-3)


def test_p11_creep_scales_inversely_with_impratio():
    S = contact.S
    v1 = contact._creep(S("a"))[0]
    v10 = contact._creep(S("b", impratio=10.0))[0]
    assert v1 / v10 == pytest.approx(10.0, rel=1e-3)
    assert v1 == pytest.approx(an.creep_velocity(contact.TH_CREEP, contact.D, 0.02), rel=1e-4)


def test_sliding_block_leaves_the_surface():
    """The consequence of D8: steady sliding of a point contact proceeds in hops."""
    assert contact._block(contact.REC, contact.TH_SLIDE)[2] > 1e-4  # more than 0.1 mm of air


@pytest.mark.parametrize("params", [dict(), dict(cone="pyramidal"), dict(box=True),
                                    dict(box=True, cone="pyramidal", solimp=contact.DEFAULT_SOLIMP),
                                    dict(box=True, cone="pyramidal", noslip=10)])
def test_sliding_chatter_is_not_specific_to_one_contact_or_cone(params):
    """A sliding body is out of contact for much of the time with one contact or four, either
    cone, default solimp, noslip on; yet the mean friction is right. Measured: 65% to 87% of steps
    without contact, least-squares acceleration within 0.3% (the bounds below leave a factor 2
    and 5, because the hop sequence is sensitive to round-off)."""
    _, _, _, fit, air = contact._block(contact.S("t", **params), contact.TH_SLIDE)
    assert air > 0.3
    assert fit == pytest.approx(an.sliding_acceleration(contact.TH_SLIDE, contact.MU), rel=1.5e-2)


def test_contact_is_lost_above_the_derived_sliding_speed():
    S = contact.S
    assert contact._driven_slide(S("below", speed=0.9 * contact.V_LOSS))[0] == 0.0
    assert contact._driven_slide(S("above", speed=1.5 * contact.V_LOSS))[0] > 0.02  # measured 0.13


def test_rk4_pendulum_period_small_amplitude_order_and_large_amplitude_sign_change():
    """D14: at 0.1 rad the RK4 period error is a clean h^4 (the predeclared band). At 2 rad an
    h^4 term (period too long) and an h^5 term that grows with time (amplitude decay shortens the
    period) have opposite signs and cancel near 5 ms, so the fitted slope there is not an order."""
    from simbreak.case import RK4_COARSE, fit_order
    case = CASES["pendulum_period"]
    err = lambda h, a: run_setting(case, Setting("RK4", h, f"theta0={a:g}", (("theta0", a),)))
    low, high = smooth.RK4_PREDECLARED[1:]
    assert low <= fit_order(RK4_COARSE, [err(h, 0.1)["error"] for h in RK4_COARSE]) <= high
    signed = lambda h: (lambda r: r["measured"] - r["analytic"])(err(h, 2.0))
    assert signed(4e-2) < 0 and signed(1e-2) < 0 and signed(2.5e-3) > 0
    a, b = np.linalg.solve([[4e-2**4, 4e-2**5], [1e-2**4, 1e-2**5]], [signed(4e-2), signed(1e-2)])
    assert a > 0 > b
    assert signed(2.5e-3) == pytest.approx(a * 2.5e-3**4 + b * 2.5e-3**5, rel=0.3)  # two terms explain it


def test_p15_rest_penetration_follows_refsafe():
    s = contact.S("clamped", timestep=2e-3, solref=(0.002, 1.0))
    unclamped = an.rest_penetration((0.002, 1.0), contact.SOLIMP)
    assert contact._rest(s) == pytest.approx(4 * unclamped, rel=1e-6)


def test_p18_every_stability_boundary_within_one_percent():
    for r in run_case(CASES["spring_stability"]):
        assert r["passed"], f"{r['integrator']} {r['variant']}: error {r['error']:.3e}"


def test_euler_matches_its_own_one_step_map():
    h = 4e-3
    w, _ = an.euler_discrete_oscillator(smooth.M_S, smooth.K_S, smooth.C_S, h)
    assert smooth._spring(Setting("Euler", h))["frequency"] == pytest.approx(w, rel=1e-5)


def test_p16_stack_stands_with_newton_and_falls_when_starved():
    assert contact._stack(Setting("implicitfast", 5e-3, "Newton", ()))[1]["collapse_time_s"] is None
    starved = Setting("implicitfast", 2e-3, "PGS", (("iterations", 1), ("solver", "PGS")))
    assert contact._stack(starved)[1]["collapse_time_s"] is not None


def test_p19_horizon_grows_slowly_and_rk4_outlasts_euler():
    lam = float(np.mean(chaos.lyapunov_reference()))
    for integ, p in (("Euler", 1), ("RK4", 4)):
        hz = [chaos._horizon(Setting(integ, h)) for h in chaos.H_HORIZON[:4]]
        gain = np.mean(np.diff(hz))  # extra seconds of agreement per halving of h
        assert 0 < gain < 2 * p * np.log(2) / lam
    assert chaos._horizon(Setting("RK4", 1e-3)) > chaos._horizon(Setting("Euler", 1e-3))


def test_cli_run_and_report(tmp_path):
    from simbreak.cli import main
    out = tmp_path / "r.json"
    assert main(["run", "projectile", "rest_penetration", "--out", str(out)]) == 0
    result = json.loads(out.read_text())
    assert result["engine_version"] == mujoco.__version__
    assert {r["case"] for r in result["rows"]} == {"projectile", "rest_penetration"}
    assert main(["report", "--results", str(out), "--out", str(tmp_path / "REPORT.md")]) == 0
    text = (tmp_path / "REPORT.md").read_text()
    assert "| projectile |" in text and (tmp_path / "plots" / "projectile.png").exists()
    assert main(["run", "no_such_case"]) == 2
