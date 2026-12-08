"""Contact cases: friction, rolling, bouncing, collisions, resting contact, stacking.

The "block" is a sphere on three slide joints (model point_contact.xml): a point mass with one
contact, for which MuJoCo's soft-contact equations have a closed form (docs/DERIVATIONS.md D7-D11).
"""
from __future__ import annotations

from functools import lru_cache

import mujoco
import numpy as np

from .. import analytic as an
from ..case import INTEGRATORS, TIMESTEPS, Case, Setting, grid
from ..mj import load, steps, tilt_gravity

G = an.G
MU, D = 0.5, 0.9
SOLREF, SOLIMP = (0.02, 1.0), (D, D, 0.001, 0.5, 2.0)
DEFAULT_SOLIMP = (0.9, 0.95, 0.001, 0.5, 2.0)
DT3 = (2e-3, 1e-3, 5e-4)
DOC_SOFT = "Computation > Soft contact model; Modeling > Solver parameters"
DOC_CONE = "Computation > Friction cones; XML reference > option/cone, option/impratio"


def S(variant, integrator="implicitfast", timestep=1e-3, **params):
    params.setdefault("cone", "elliptic")
    return Setting(integrator, timestep, variant, tuple(sorted(params.items())))


REC = S("elliptic")


def _sweep(variant, timesteps=DT3, **params):
    return [S(variant, i, h, **params) for i in INTEGRATORS for h in timesteps]


# --- block on an incline ----------------------------------------------------------------------
FRICTION_VARIANTS = [
    S("elliptic, 45 deg", direction=45.0),
    S("pyramidal", cone="pyramidal"),
    S("pyramidal, 45 deg", cone="pyramidal", direction=45.0),
    S("elliptic, impratio=10, 45 deg", impratio=10.0, direction=45.0),
    S("elliptic, solref=(0.005, 1)", solref=(0.005, 1.0)),
    S("elliptic, default solimp", solimp=DEFAULT_SOLIMP),
]


@lru_cache(maxsize=None)
def _block(s, theta):
    """A body on an incline, from rest. Returns the tangential speed (down the slope) at 0.5 s and
    1.0 s, the largest height above the starting height reached in between (0 for a body that
    stays in contact), the least-squares slope of speed against time over the same window, and the
    fraction of those steps that begin with no contact at all. The body is the point contact
    unless the setting has box=True (box.xml: a free box on four contact points)."""
    box = bool(s.get("box"))
    m, d = load("box.xml" if box else "point_contact.xml", s)
    if box:
        m.geom_friction[:, 0] = MU
    tilt_gravity(m, theta, s.get("direction", 0.0))
    if not box:  # start at the resting depth so the normal direction has no transient
        d.qpos[2] = -an.rest_penetration(m.geom_solref[1], m.geom_solimp[1], s.timestep, G * np.cos(theta))
    z0 = d.qpos[2] if box else 0.0
    phi = np.radians(s.get("direction", 0.0))
    down = np.array([np.cos(phi), np.sin(phi)])
    steps(m, d, 0.5)
    n = int(round(0.5 / s.timestep))
    v, hop, air = np.empty(n + 1), 0.0, 0
    for k in range(n):
        v[k] = d.qvel[:2] @ down
        air += d.ncon == 0
        mujoco.mj_step(m, d)
        hop = max(hop, d.qpos[2] - z0)
    v[n] = d.qvel[:2] @ down
    fit = np.polyfit(np.arange(n + 1) * s.timestep, v, 1)[0]
    return float(v[0]), float(v[n]), float(hop), float(fit), air / n


def _accel(s, theta):
    v1, v2 = _block(s, theta)[:2]
    return (v2 - v1) / 0.5


def _slide(s):
    _, _, hop, fit, air = _block(s, TH_SLIDE)
    return _accel(s, TH_SLIDE), {"max_height_above_surface_m": hop, "least_squares_acceleration": fit,
                                 "least_squares_error": float(abs(fit / an.sliding_acceleration(TH_SLIDE, _mu_eff(s)) - 1)),
                                 "fraction_of_steps_without_contact": air}


def _mu_eff(s):
    return an.effective_mu(MU, s.get("cone"), s.get("direction", 0.0))


@lru_cache(maxsize=None)
def _threshold(s):
    lo, hi = np.radians(2.0), np.radians(45.0)
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if _accel(s, mid) > 1e-3 * G else (mid, hi)
    return float(np.tan((lo + hi) / 2))


TH_SLIDE, TH_CREEP = np.radians(35.0), np.radians(10.0)


def _creep(s):
    v1, v2 = _block(s, TH_CREEP)[:2]
    return v2, {"speed_at_0.5s": v1}


def _creep_analytic(s):
    if s.get("cone") != "elliptic":
        return None  # no prediction was made for the pyramidal coefficient
    return an.creep_velocity(TH_CREEP, D, s.get("solref", SOLREF)[0], s.get("impratio", 1.0))


CREEP_VARIANTS = [
    S("elliptic, impratio=10", impratio=10.0),
    S("elliptic, impratio=100", impratio=100.0),
    S("elliptic, solref=(0.005, 1)", solref=(0.005, 1.0)),
    S("pyramidal", cone="pyramidal"),
    S("pyramidal, impratio=10", cone="pyramidal", impratio=10.0),
    S("pyramidal, impratio=100", cone="pyramidal", impratio=100.0),
]

# Does the hopping of a sliding contact depend on the test body or on the settings? (added in review)
SLIDE_VARIANTS = [
    S("elliptic, noslip=10", noslip=10),
    S("elliptic, solref=(0.1, 1)", solref=(0.1, 1.0)),
    S("pyramidal, default solimp", cone="pyramidal", solimp=DEFAULT_SOLIMP),
    S("box, elliptic", box=True),
    S("box, pyramidal", box=True, cone="pyramidal"),
    S("box, pyramidal, default solimp", box=True, cone="pyramidal", solimp=DEFAULT_SOLIMP),
    S("box, pyramidal, noslip=10", box=True, cone="pyramidal", noslip=10),
    S("box, elliptic, solref=(0.1, 1)", box=True, solref=(0.1, 1.0)),
]


@lru_cache(maxsize=None)
def _driven_slide(s):
    """The point contact dragged over a level plane at a fixed speed for 1 s (the tangential
    velocity is reset every step): fraction of steps that begin with no contact."""
    m, d = load("point_contact.xml", s)
    d.qpos[2] = -an.rest_penetration(SOLREF, SOLIMP, s.timestep)
    air, n = 0, int(round(1.0 / s.timestep))
    for _ in range(n):
        d.qvel[0] = s.get("speed")
        mujoco.mj_forward(m, d)  # so that ncon belongs to this state
        air += d.ncon == 0
        mujoco.mj_step(m, d)
    return air / n, {"speed_over_contact_loss_speed": s.get("speed") / V_LOSS}


V_ABOVE_WEIGHT, V_LOSS = an.sliding_liftoff_speeds(MU, D, SOLREF[0])  # 0.049 and 0.069 m/s

# --- sliding: normal force and stopping distance (added after the first results, see NOTE) ------
def _sliding_force(s):
    m, d = load("point_contact.xml", s)
    d.qpos[2] = -an.rest_penetration(SOLREF, SOLIMP, s.timestep)
    d.qvel[0] = s.get("speed")
    mujoco.mj_forward(m, d)
    f = np.zeros(6)
    mujoco.mj_contactForce(m, d, 0, f)
    return float(f[0]), {"weight_N": G, "friction_over_normal": float(np.hypot(f[1], f[2]) / f[0])}


def _sliding_force_analytic(s):
    return an.sliding_normal_force(1.0, MU, D, 2 / SOLREF[0], s.get("speed"), s.get("impratio", 1.0))


V_STOP = 2.0


@lru_cache(maxsize=None)
def _stop(s):
    m, d = load("box.xml", s)
    d.qvel[0] = V_STOP
    z0, lift = d.qpos[2], 0.0
    for _ in range(int(round(2.0 / s.timestep))):
        mujoco.mj_step(m, d)
        lift = max(lift, d.qpos[2] - z0)
    return float(d.qpos[0]), {"max_lift_m": float(lift), "final_speed": float(d.qvel[0])}


# --- rolling sphere ---------------------------------------------------------------------------
TH_ROLL = np.radians(10.0)


@lru_cache(maxsize=None)
def _roll(s):
    m, d = load("rolling.xml", s)
    tilt_gravity(m, TH_ROLL)
    if s.get("shell"):
        m.body_inertia[1] = 2 / 3 * m.body_mass[1] * 0.1**2
        mujoco.mj_setConst(m, d)  # required after changing inertia (Programming > mjModel changes)
    steps(m, d, 0.5)
    v1 = d.qvel[0]
    steps(m, d, 0.5)
    return float((d.qvel[0] - v1) / 0.5)


def _roll_analytic(s):
    if s.get("mu", 1.0) < 2 / 7 * np.tan(TH_ROLL):
        return an.sliding_acceleration(TH_ROLL, s.get("mu"))
    return an.rolling_acceleration(TH_ROLL, 2 / 3 if s.get("shell") else 2 / 5)


# --- bouncing ball ----------------------------------------------------------------------------
DROP = 0.05


def _kb(zeta, K=1e4):
    return (-float(K), -float(2 * zeta * np.sqrt(K)))


BOUNCE_BASE = dict(solref=_kb(0.1))


@lru_cache(maxsize=None)
def _bounce(s):
    m, d = load("point_contact.xml", s)
    d.qpos[2] = DROP
    z, v = [DROP], [0.0]
    while d.time < 1.0:
        mujoco.mj_step(m, d)
        z.append(d.qpos[2])
        v.append(d.qvel[2])
    z, v = np.array(z), np.array(v)
    i_in = int(np.argmax(z < 0)) - 1  # last sample above the surface
    after = np.nonzero((z > 0) & (np.arange(len(z)) > i_in))[0]
    if i_in < 0 or len(after) == 0:
        return 0.0, {"contact_steps": None}
    i_out = int(after[0])
    speed = lambda i: np.sqrt(v[i] ** 2 + 2 * G * z[i])  # speed carried back to the surface
    e = float(speed(i_out) / speed(i_in))
    return e, {"contact_steps": i_out - i_in - 1, "energy_lost_fraction": 1 - e * e}


def _bounce_analytic(s):
    K, B = an.solref_to_KB(s.get("solref"), D, s.timestep)
    return an.restitution(K, B, D, np.sqrt(2 * G * DROP))


# --- resting contact --------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _rest(s):
    m, d = load("point_contact.xml", s)
    steps(m, d, 3.0)
    return float(-d.qpos[2])


def _rest_analytic(s):
    return an.rest_penetration(s.get("solref", SOLREF), s.get("solimp", SOLIMP), s.timestep)


def _rest_box(s):
    m, d = load("box.xml", s)
    steps(m, d, 3.0)
    mujoco.mj_forward(m, d)
    depth, single = float(-d.contact[0].dist), an.rest_penetration(SOLREF, SOLIMP, s.timestep)
    return depth, {"contacts": int(d.ncon), "single_contact_formula": single,
                   "ratio_to_single_contact": depth / single}


# --- two-body collision -----------------------------------------------------------------------
M1, M2, V1 = 1.0, 3.0, 1.0


@lru_cache(maxsize=None)
def _collide(s):
    m, d = load("collision.xml", s)
    d.qvel[0] = V1
    p = []
    for _ in range(int(round(1.0 / s.timestep))):
        mujoco.mj_step(m, d)
        p.append(M1 * d.qvel[0] + M2 * d.qvel[1])
    return float(d.qvel[1]), float(np.max(np.abs(np.array(p) - M1 * V1)) / (M1 * V1))


# --- stack of boxes ---------------------------------------------------------------------------
T_STACK = 10.0


@lru_cache(maxsize=None)
def _stack(s):
    m, d = load("stack5.xml", s)
    top = 7 * 4  # qpos index of the fifth free joint
    x0, z0 = d.qpos[top:top + 2].copy(), d.qpos[top + 2]
    n = max(1, int(round(0.1 / s.timestep)))
    drift, collapse = 0.0, None
    while d.time < T_STACK - 1e-9:
        mujoco.mj_step(m, d, n)
        if not np.all(np.isfinite(d.qpos)) or d.qpos[top + 2] < 0.8 * z0:
            collapse = float(d.time)
            break
        drift = max(drift, float(np.linalg.norm(d.qpos[top:top + 2] - x0)))
    return (np.inf if collapse else drift), {"collapse_time_s": collapse,
                                             "sag_m": float(z0 - d.qpos[top + 2])}


def _stack_settings():
    out = [Setting(i, h, "Newton", ()) for i in ("implicitfast", "Euler")
           for h in (1e-3, 2e-3, 5e-3, 1e-2, 2e-2)]
    for solver in ("Newton", "PGS", "CG"):
        for it in (1, 3, 10, 100):
            out.append(Setting("implicitfast", 2e-3, f"{solver}, {it} iterations",
                               (("iterations", it), ("solver", solver))))
    return out


MJ = "mujoco"
CASES = [
    Case("incline_threshold", "Block on an incline: slip threshold",
         "tan of the angle at which the block starts to accelerate (expected mu = 0.5)",
         "point_contact.xml", "D7", REC, _sweep("elliptic") + FRICTION_VARIANTS,
         lambda s: float(np.tan(an.slip_threshold_angle(_mu_eff(s)))), {MJ: _threshold}, 5e-3,
         by_design=DOC_CONE),
    Case("incline_acceleration", "Block on an incline: sliding acceleration",
         "acceleration at 35 degrees [m/s^2]", "point_contact.xml", "D7", REC,
         _sweep("elliptic") + FRICTION_VARIANTS + SLIDE_VARIANTS,
         lambda s: an.sliding_acceleration(TH_SLIDE, _mu_eff(s)),
         {MJ: _slide}, 1e-2, by_design=DOC_CONE),
    Case("incline_creep", "Block on an incline: creep below the threshold",
         "steady creep speed at 10 degrees [m/s]; rigid Coulomb friction would give 0",
         "point_contact.xml", "D8", REC, _sweep("elliptic") + CREEP_VARIANTS,
         _creep_analytic, {MJ: _creep}, 5e-2, by_design=DOC_SOFT),
    Case("sliding_normal_force", "Sliding block: normal force depends on sliding speed",
         "normal force on a 1 kg block sliding on a level plane at its resting depth [N]; "
         "rigid Coulomb friction would give the weight, 9.81 N", "point_contact.xml", "D8",
         S("1 m/s", speed=1.0),
         [S(f"{v:g} m/s", i, 1e-3, speed=v) for v in (0.1, 1.0) for i in INTEGRATORS]
         + [S("1 m/s, impratio=10", speed=1.0, impratio=10.0)],
         _sliding_force_analytic, {MJ: _sliding_force}, 1e-6,
         by_design="Computation > Soft contact model > Physical realism and soft contacts"),
    Case("sliding_contact_loss", "Sliding block: speed above which contact is lost (report only)",
         "fraction of steps without contact when dragged over a level plane at a fixed speed; "
         "D8 predicts 0 below 0.069 m/s and more than 0 above", "point_contact.xml", "D8",
         S("1 m/s", speed=1.0),
         [S(f"{f:g} x contact-loss speed", speed=f * V_LOSS) for f in (0.5, 0.9, 1.5, 3.0)]
         + [S("1 m/s", speed=1.0)],
         lambda s: None, {MJ: _driven_slide}, None,
         by_design="Computation > Soft contact model > Physical realism and soft contacts"),
    Case("sliding_stop", "Sliding box: stopping distance",
         "distance a box launched at 2 m/s slides before stopping, mu = 0.5 [m]", "box.xml", "D7",
         S("elliptic", mu=0.5),
         [S("elliptic", i, h, mu=0.5) for i in INTEGRATORS for h in DT3]
         + [S("pyramidal", cone="pyramidal", mu=0.5), S("elliptic, impratio=10", impratio=10.0, mu=0.5)],
         lambda s: V_STOP**2 / (2 * 0.5 * G), {MJ: _stop}, 2e-2, by_design=DOC_SOFT),
    Case("rolling", "Sphere rolling down an incline", "acceleration at 10 degrees [m/s^2]",
         "rolling.xml", "D9", REC,
         _sweep("elliptic") + [S("thin shell", shell=True), S("mu=0.02 (slides)", mu=0.02)],
         _roll_analytic, {MJ: _roll}, 1e-2),
    Case("bounce", "Bouncing ball: restitution implied by solref",
         "rebound speed / impact speed", "point_contact.xml", "D11",
         S("K=1e4, zeta=0.1", **BOUNCE_BASE),
         [S("K=1e4, zeta=0.1", i, h, **BOUNCE_BASE) for i in INTEGRATORS for h in TIMESTEPS]
         + [S(f"K=1e4, zeta={z:g}", solref=_kb(z)) for z in (0.0, 0.3, 1.0)]
         + [S("K=1e6, zeta=0.1", "implicitfast", h, solref=_kb(0.1, 1e6)) for h in TIMESTEPS]
         + [S("solref=(0.01, 0.3)", solref=(0.01, 0.3))],
         _bounce_analytic, {MJ: _bounce}, 2e-2, by_design=DOC_SOFT),
    Case("rest_penetration", "Resting contact: penetration depth",
         "depth of a resting sphere [m]; a rigid contact would give 0", "point_contact.xml", "D10",
         S("solref=(0.02, 1)"),
         [S("solref=(0.02, 1)", i, h) for i in INTEGRATORS for h in TIMESTEPS]
         + [S("direct K=1e4, B=200", solref=(-1e4, -200.0)),
            S("default solimp", solimp=DEFAULT_SOLIMP),
            S("solref=(0.002, 1), refsafe raises it to 2h", "implicitfast", 2e-3, solref=(0.002, 1.0))],
         _rest_analytic, {MJ: _rest}, 1e-6, by_design=DOC_SOFT),
    Case("rest_box", "Resting contact: box on four contacts (report only)",
         "depth of a resting box [m]", "box.xml", "D10", REC, [REC, S("pyramidal", cone="pyramidal")],
         lambda s: None, {MJ: _rest_box}, None, by_design=DOC_SOFT),
    Case("collision_velocity", "Two-body elastic collision: velocity exchange",
         "velocity of the struck body [m/s]", "collision.xml", "D12", REC,
         [S("elliptic", i, h) for i in INTEGRATORS for h in TIMESTEPS],
         lambda s: an.elastic_collision(M1, M2, V1)[1], {MJ: lambda s: _collide(s)[0]}, 1e-2),
    Case("collision_momentum", "Two-body collision: total momentum",
         "max drift of total momentum, relative", "collision.xml", "D12", REC,
         [S("elliptic", i, h) for i in INTEGRATORS for h in TIMESTEPS],
         lambda s: 0.0, {MJ: lambda s: _collide(s)[1]}, 1e-12),
    Case("stack", "Stack of five boxes: drift over 10 s",
         "max sideways drift of the top box [m] (inf = collapsed); a static stack gives 0",
         "stack5.xml", "D10", Setting("implicitfast", 2e-3, "Newton", ()), _stack_settings(),
         lambda s: 0.0, {MJ: _stack}, 1e-3, by_design=DOC_SOFT),
]
