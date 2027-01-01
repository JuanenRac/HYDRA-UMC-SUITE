# =============================================================================
# HYDRA-UMC SUITE - reach.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Where the tool of each model can be, and what a Work asks of it, with no Qt and no network:
#   - the position of the tool of a model from its first three joints, in the frame HYDRA-UMC STUDIO uses for the
#     points of a Work (millimetres, Z up, x = scene x and y = minus scene z, the origin on the base at the height
#     STUDIO calibrates for the model), read from the chain itself
#   - the inverse of that: among the postures that reach a position, the one that moves the joints least from the
#     posture given, and how far from the position (in millimetres) it leaves the tool
#   - a portable Work point (joints of the generic two-link arm, or a Cartesian pose) read as a pose
#   - the largest factor, about the base, at which every point of a Work fits within a tolerance
# The chains are the ones of render/kinematics.py (the same as STUDIO's, which a test of each program pins to the official
# DH tables of the UR arms), the joint ranges are those of joint_limits.py. A model whose forward
# kinematics could not be built has no entry in SUPPORTED_MODELS: its Works are not scaled.
# =============================================================================
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

import numpy as np

from .joint_limits import joint_range_deg
from .render import kinematics as K

DEFAULT_REACH_TOLERANCE_MM = 5.0
#: Where a Work may miss the pose it asks for and still be imported, in millimetres: the key of hydra_suite_config.json and its bounds.
TOLERANCE_CONFIG_KEY = "work_reach_tolerance_mm"
MIN_TOLERANCE_MM = 0.5
MAX_TOLERANCE_MM = 50.0
MIN_SCALE = 0.1
SCALE_STEP = 0.05

#: Calibrated by STUDIO for these models (the height of the tool at its own home pose, in mm).
_Z_OFFSET_MM = {"Parol6 (6-DOF)": 334.0, "AR3 (6-DOF)": 541.0, "AR4 (6-DOF)": 177.0, "Faze4 (6-DOF)": 597.0}
#: Models whose height is measured from their home pose (the others: from the pose with every joint at zero).
_HOME_HEIGHT = {
    "Parol6 (6-DOF)", "UR3e (6-DOF)", "UR5e (6-DOF)", "UR10e (6-DOF)", "UR16e (6-DOF)", "UR20 (6-DOF)",
    "xArm6 (6-DOF)", "Lite 6 (6-DOF)", "Gen3 Lite (6-DOF)", "Gen2 (6-DOF)", "PiPER (6-DOF)",
}
#: Models whose base joint is aligned to the opposite vertical in STUDIO.
_ROOT_DOWN = {"Koch v1.1 (5-DOF)"}


def tolerance_from_config(config: object) -> float:
    """The reach tolerance of the Work import: `work_reach_tolerance_mm` of the configuration file when it is a number inside
    the bounds, else the default (5 mm). A value that is not a number, not finite or outside the bounds is not used."""

    value = config.get(TOLERANCE_CONFIG_KEY) if isinstance(config, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return DEFAULT_REACH_TOLERANCE_MM
    return float(value) if MIN_TOLERANCE_MM <= value <= MAX_TOLERANCE_MM else DEFAULT_REACH_TOLERANCE_MM


def generic_cartesian(j1: float, j2: float, j3: float, j4: float = 0.0, j5: float = 0.0, j6: float = 0.0) -> tuple[float, float, float, float, float, float]:
    """The pose of the generic two-link arm (160 mm + 200 mm over a 195 mm column): how a portable Work point that
    holds joints is read."""
    a1, a2, a3 = math.radians(j1), math.radians(j2), math.radians(j3)
    theta = -a2
    radius = 160 * math.sin(theta) + 200 * math.sin(theta + a3)
    height = 160 * math.cos(theta) + 200 * math.cos(theta + a3)
    return radius * math.cos(a1), radius * math.sin(a1), height + 195.0, j4, j5 + j2 - j3 + 180.0, j6


def _spin_batch(axis: tuple[float, float, float], angles: np.ndarray) -> np.ndarray:
    v = np.array(axis, dtype=np.float64)
    x, y, z = v / np.linalg.norm(v)
    c, s = np.cos(angles), np.sin(angles)
    C = 1 - c
    m = np.zeros((angles.shape[0], 4, 4))
    m[:, 0, 0] = x * x * C + c
    m[:, 0, 1] = x * y * C - z * s
    m[:, 0, 2] = x * z * C + y * s
    m[:, 1, 0] = y * x * C + z * s
    m[:, 1, 1] = y * y * C + c
    m[:, 1, 2] = y * z * C - x * s
    m[:, 2, 0] = z * x * C - y * s
    m[:, 2, 1] = z * y * C + x * s
    m[:, 2, 2] = z * z * C + c
    m[:, 3, 3] = 1.0
    return m


@dataclass
class _Rig:
    root: np.ndarray
    fixed: list[np.ndarray]  # translation @ rpy of each of the first three joints
    axes: list[tuple[float, float, float]]
    tail: np.ndarray  # the rest of the chain with every joint at zero (4x4)
    z_offset_mm: float
    ranges: list[tuple[float, float]]


_RIGS: dict[str, _Rig | None] = {}
_GRIDS: dict[str, tuple[np.ndarray, np.ndarray]] = {}


def _chain_of(model: str) -> tuple[list[K.JointStep], np.ndarray] | None:
    entry = K.ROBOT_REGISTRY.get(model)
    if entry is None or entry.family == "generic":
        return None
    if entry.family == "ur":
        chain, root = list(entry.chain), K.UR_ROOT
        chain = [K.JointStep(s.pos, s.rpy, (0.0, 0.0, 1.0)) for s in chain]
    else:
        cfg = entry.quat_config
        chain = list(cfg.chain)
        c0 = chain[0]
        axis_world = K.rpy_matrix(c0.rpy)[:3, :3] @ np.array(c0.axis, dtype=np.float64)
        target = (0.0, -1.0, 0.0) if model in _ROOT_DOWN else cfg.root_axis_target
        root = K.align_vectors_matrix(axis_world, target)
    return chain, root


def _build(model: str) -> _Rig | None:
    try:
        built = _chain_of(model)
        if built is None:
            return None
        chain, root = built
        fixed = [K.translation(s.pos) @ K.rpy_matrix(s.rpy) for s in chain[:3]]
        axes = [s.axis for s in chain[:3]]
        tail = np.eye(4)
        for s in chain[3:]:
            tail = tail @ K.translation(s.pos) @ K.rpy_matrix(s.rpy)
        rig = _Rig(root, fixed, axes, tail, 0.0, [joint_range_deg(model, j) for j in ("j1", "j2", "j3")])
        if model in _Z_OFFSET_MM:
            rig.z_offset_mm = _Z_OFFSET_MM[model]
        else:
            home = K.ROBOT_REGISTRY[model].home_pose_deg
            at = (home.get("j1", 0.0), home.get("j2", 0.0), home.get("j3", 0.0)) if model in _HOME_HEIGHT else (0.0, 0.0, 0.0)
            rig.z_offset_mm = float(_world_position(rig, np.array([at]))[0][1] * 1000.0)
        return rig
    except Exception:
        return None


def _rig(model: str) -> _Rig | None:
    if model not in _RIGS:
        _RIGS[model] = _build(model)
    return _RIGS[model]


def _world_position(rig: _Rig, joints_deg: np.ndarray) -> np.ndarray:
    n = joints_deg.shape[0]
    t = np.broadcast_to(rig.root, (n, 4, 4)).copy()
    for i in range(3):
        t = t @ rig.fixed[i] @ _spin_batch(rig.axes[i], np.radians(joints_deg[:, i]))
    t = t @ rig.tail
    return t[:, :3, 3]


def _cartesian_batch(rig: _Rig, joints_deg: np.ndarray) -> np.ndarray:
    p = _world_position(rig, joints_deg)
    return np.stack([p[:, 0] * 1000.0, -p[:, 2] * 1000.0, p[:, 1] * 1000.0 - rig.z_offset_mm], axis=1)


#: The models whose reach can be worked out here (every model of the registry but the generic one).
def supported_models() -> list[str]:
    return [m for m in K.ROBOT_REGISTRY if _rig(m) is not None]


def is_supported(model: str | None) -> bool:
    return bool(model) and _rig(model) is not None


def position_param(model: str | None, joints: dict) -> dict[str, float] | None:
    """`position` of a jog that carries joints: where the tool is with them, so the server does not keep the old one.
    None for a model with no kinematics here."""
    if not model or not is_supported(model):
        return None
    x, y, z = forward(model, float(joints["j1"]), float(joints["j2"]), float(joints["j3"]))
    return {"x": round(x, 3), "y": round(y, 3), "z": round(z, 3)}


def jog_params(model: str | None, joints: dict) -> dict:
    """The parameters of a move of the joints alone (an amount of 0), with the position that goes with them."""
    params: dict = {"axis": "x", "amount": 0, "target": "robot", "joints": joints}
    position = position_param(model, joints)
    if position is not None:
        params["position"] = position
    return params


def jumps(points: list[dict], solved: set[int], before: dict | None, max_step_deg: float) -> list[int]:
    """The numbers (from 1) of the solved points that swing a joint more than `max_step_deg` from the point before them
    (the first one from `before`, where the arm is). Points made of the robot's own joints are not judged."""
    found: list[int] = []
    previous = before
    for index, point in enumerate(points):
        if index in solved and previous is not None:
            if any(abs(float(point[name]) - float(previous.get(name, point[name]))) > max_step_deg for name in ("j1", "j2", "j3", "j4", "j5", "j6")):
                found.append(index + 1)
        previous = point
    return found


def forward(model: str, j1: float, j2: float, j3: float) -> tuple[float, float, float]:
    rig = _rig(model)
    if rig is None:
        raise ValueError(f"no kinematics for {model}")
    x, y, z = _cartesian_batch(rig, np.array([[j1, j2, j3]], dtype=np.float64))[0]
    return float(x), float(y), float(z)


def _grid(model: str, rig: _Rig) -> tuple[np.ndarray, np.ndarray]:
    if model not in _GRIDS:
        axes = []
        for lo, hi in rig.ranges:
            count = max(5, min(19, int(round((hi - lo) / 20.0)) + 1))
            axes.append(np.linspace(lo, hi, count))
        mesh = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
        _GRIDS[model] = (mesh, _cartesian_batch(rig, mesh))
    return _GRIDS[model]


@dataclass(frozen=True)
class Solution:
    joints: tuple[float, float, float]
    residual_mm: float


#: A posture this close to the target (mm) reaches it.
_REACHED_MM = 0.01


def _fit_angle(value: float, lo: float, hi: float) -> float:
    """The angle a whole number of turns from `value` inside [lo, hi], or `value` clamped when none fits."""
    if lo <= value <= hi:
        return value
    shifted = value - 360.0 * math.floor((value - (lo + hi) / 2.0) / 360.0 + 0.5)
    return shifted if lo <= shifted <= hi else min(hi, max(lo, value))


def _descend(rig: _Rig, start: np.ndarray, goal: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> tuple[np.ndarray, float]:
    """Damped least squares from one posture; every step stays inside the limits."""
    q = np.clip(start, lo, hi)
    error = goal - _cartesian_batch(rig, q[None, :])[0]
    miss = float(np.linalg.norm(error))
    damping = 1.0
    stalled = 0
    for _ in range(60):
        if miss <= 1e-4:
            break
        probes = np.repeat(q[None, :], 4, axis=0)
        for k in range(3):
            probes[k + 1, k] += 0.01
        at = _cartesian_batch(rig, probes)
        jac = ((at[1:] - at[0]) / 0.01).T  # d position / d joint, per degree
        delta = np.linalg.solve(jac.T @ jac + (damping**2) * np.eye(3), jac.T @ error)
        biggest = float(np.max(np.abs(delta)))
        if biggest > 10.0:
            delta *= 10.0 / biggest
        moved = np.clip(q + delta, lo, hi)
        moved_error = goal - _cartesian_batch(rig, moved[None, :])[0]
        moved_miss = float(np.linalg.norm(moved_error))
        if moved_miss < miss:
            gain = miss - moved_miss
            q, error, miss = moved, moved_error, moved_miss
            damping = max(0.01, damping / 3.0)
            stalled = stalled + 1 if gain < 1e-3 else 0
            if gain < 1e-6 or stalled >= 3:
                break
        else:
            damping *= 4.0
            if damping > 1e4:
                break
    return q, miss


def _swing(q: np.ndarray, seed: np.ndarray) -> float:
    return float(np.max(np.abs(q - seed)))


def inverse(model: str, target: tuple[float, float, float], seed: tuple[float, float, float] | None = None) -> Solution:
    """The joints j1..j3 that put the tool at a position moving least from `seed` (the home pose when there is none),
    inside the range of the model, and how far the tool stays from it. Out of reach: the closest posture."""
    rig = _rig(model)
    if rig is None:
        raise ValueError(f"no kinematics for {model}")
    goal = np.array(target, dtype=np.float64)
    lo = np.array([r[0] for r in rig.ranges])
    hi = np.array([r[1] for r in rig.ranges])
    if seed is None:
        home = K.ROBOT_REGISTRY[model].home_pose_deg
        seed = (home.get("j1", 0.0), home.get("j2", 0.0), home.get("j3", 0.0))
    origin = np.array([_fit_angle(float(v), *rig.ranges[i]) for i, v in enumerate(seed)])

    def solution(q: np.ndarray, miss: float) -> Solution:
        return Solution((float(q[0]), float(q[1]), float(q[2])), float(miss))

    first = _descend(rig, origin, goal, lo, hi)
    if first[1] < _REACHED_MM and _swing(first[0], origin) <= 20.0:
        return solution(*first)

    mesh, positions = _grid(model, rig)
    order = np.argsort(np.linalg.norm(positions - goal, axis=1), kind="stable")
    starts: list[np.ndarray] = []

    def take(indices: Iterable[int], count: int) -> None:
        added = 0
        for index in indices:
            if added >= count:
                return
            if all(_swing(s, mesh[index]) > 45.0 for s in starts):
                starts.append(mesh[index])
                added += 1

    # The postures that land closest to the target, and among those that land near it the ones closest to the seed.
    take(order, 6)
    near = order[:400]
    take(near[np.argsort(np.max(np.abs(mesh[near] - origin), axis=1), kind="stable")], 6)
    found = [first] + [_descend(rig, s, goal, lo, hi) for s in starts]

    reaching = [f for f in found if f[1] < _REACHED_MM]
    if reaching:
        return solution(*min(reaching, key=lambda f: _swing(f[0], origin)))
    closest = min(f[1] for f in found)
    return solution(*min((f for f in found if f[1] <= closest + 0.5), key=lambda f: _swing(f[0], origin)))


# --- Works ---------------------------------------------------------------------------------------------------------

@dataclass
class PortablePoint:
    """A point of a Work that is a pose, not joints of the robot: x, y, z in mm and the wrist angles a, b, c."""

    x: float
    y: float
    z: float
    a: float = 0.0
    b: float = 0.0
    c: float = 0.0


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def portable_pose(raw: dict) -> PortablePoint | None:
    """The pose a portable point asks for: its x, y, z when it has them, else the generic arm read from its joints."""
    x, y, z = _number(raw.get("x")), _number(raw.get("y")), _number(raw.get("z"))
    if x is not None and y is not None and z is not None:
        return PortablePoint(x, y, z, _number(raw.get("a")) or 0.0, _number(raw.get("b")) or 0.0, _number(raw.get("c")) or 0.0)
    joints = [_number(raw.get(name)) for name in ("j1", "j2", "j3", "j4", "j5", "j6")]
    if any(v is None for v in joints):
        return None
    px, py, pz, a, b, c = generic_cartesian(*joints)  # type: ignore[arg-type]
    return PortablePoint(px, py, pz, a, b, c)


@dataclass
class WorkReading:
    """What a Work file holds for one model: the entries to import, the points that could not be read and the points of
    another robot (joints outside the range of this model)."""

    #: {"number": n, "joints": {...}} for a point made for this robot, {"number": n, "pose": PortablePoint} for a portable one
    entries: list[dict[str, object]]
    skipped: int
    outside: list[int]

    @property
    def migrated(self) -> int:
        """Portable points (no motionType): authoring data that is turned into joints of the model on import."""
        return sum(1 for entry in self.entries if "pose" in entry)


_JOINTS = ("j1", "j2", "j3", "j4", "j5", "j6")


def read_work_points(model: str, raw_points: list) -> WorkReading:
    """A point is native (joints of this robot, `"motionType": "model-joints"`), or portable like STUDIO's, with no motionType:
    joints of the generic arm or a Cartesian pose, which the inverse kinematics of the model turns into its own joints.
    Where the model cannot be solved, joints are taken as they are, like a native point."""

    can_solve = is_supported(model)
    entries: list[dict[str, object]] = []
    skipped = 0
    outside: list[int] = []
    for number, raw in enumerate(raw_points, start=1):
        if not isinstance(raw, dict):
            skipped += 1
            continue
        has_joints = all(isinstance(raw.get(joint), (int, float)) and not isinstance(raw.get(joint), bool) for joint in _JOINTS)
        if raw.get("motionType") == "model-joints" or (not can_solve and has_joints):
            if not has_joints:
                skipped += 1
                continue
            point: dict[str, object] = {joint: float(raw[joint]) for joint in _JOINTS}
            if any(not (joint_range_deg(model, joint)[0] - 0.5 <= point[joint] <= joint_range_deg(model, joint)[1] + 0.5) for joint in _JOINTS):  # type: ignore[operator]
                outside.append(number)
                continue
            entries.append({"number": number, "joints": point})
            continue
        pose = portable_pose(raw) if can_solve else None
        if pose is None:
            skipped += 1
            continue
        entries.append({"number": number, "pose": pose})
    return WorkReading(entries, skipped, outside)


def solve_pose(model: str, pose: PortablePoint, seed: tuple[float, float, float] | None = None) -> tuple[dict[str, float], float]:
    """All six joints for a pose (the wrist ones follow a, b, c inside their ranges) and the distance, in mm, between
    the pose asked for and the one the joints give."""
    solution = inverse(model, (pose.x, pose.y, pose.z), seed)
    joints = {"j1": solution.joints[0], "j2": solution.joints[1], "j3": solution.joints[2]}
    for name, wanted in (("j4", pose.a), ("j5", pose.b), ("j6", pose.c)):
        joints[name] = _fit_angle(wanted, *joint_range_deg(model, name))
    return joints, solution.residual_mm


#: A wrist angle further than this (degrees) from the one asked for is not the same orientation of the tool.
WRIST_TOLERANCE_DEG = 0.5


def wrist_error(pose: PortablePoint, joints: dict[str, float]) -> float:
    """How far, in degrees, the tool is turned from what the point asks: the wrist angles that did not fit the ranges
    of the model were cut short, which the distance in mm does not show."""
    return max(abs((wanted - joints[name] + 180.0) % 360.0 - 180.0) for name, wanted in (("j4", pose.a), ("j5", pose.b), ("j6", pose.c)))


def scaled(pose: PortablePoint, factor: float) -> PortablePoint:
    return PortablePoint(pose.x * factor, pose.y * factor, pose.z * factor, pose.a, pose.b, pose.c)


@dataclass
class ReachScale:
    scale: float
    fits: bool
    remaining: int


def count_over(model: str, poses: list[PortablePoint], tolerance_mm: float, factor: float, limit: int | None = None) -> int:
    """How many poses, scaled by the factor, stay further than the tolerance from what the arm can take (counting
    stops past `limit`, when only a smaller count matters)."""
    over = 0
    seed = None
    for pose in poses:
        joints, residual = solve_pose(model, scaled(pose, factor), seed)
        seed = (joints["j1"], joints["j2"], joints["j3"])
        if not residual <= tolerance_mm:
            over += 1
            if limit is not None and over > limit:
                break
    return over


def _search_scale(model: str, poses: list[PortablePoint], tolerance_mm: float) -> ReachScale:
    """The largest factor (in steps of 5 %, never below 10 %) at which every pose is within the tolerance, scaling
    about the base of the robot; when none fits, the one that leaves the fewest poses over the tolerance."""
    steps = int(math.floor((1 - MIN_SCALE) / SCALE_STEP + 1e-9))
    factors = [round(1 - i * SCALE_STEP, 3) for i in range(steps + 1)]
    first = count_over(model, poses, tolerance_mm, factors[0])
    if first == 0:
        return ReachScale(1.0, True, 0)
    # The factors are tried from the largest down, three steps at a time; once one fits, the two before it are
    # tried so that the largest factor that fits is the one returned. (A point can be too close to the base for the
    # smallest factors, so a smaller factor does not always fit when a larger one does.)
    best = ReachScale(1.0, False, first)
    for index in range(3, len(factors), 3):
        remaining = count_over(model, poses, tolerance_mm, factors[index], best.remaining)
        if remaining == 0:
            for earlier in (index - 2, index - 1):
                if count_over(model, poses, tolerance_mm, factors[earlier], 0) == 0:
                    return ReachScale(factors[earlier], True, 0)
            return ReachScale(factors[index], True, 0)
        if remaining < best.remaining:
            best = ReachScale(factors[index], False, remaining)
    return best


#: Poses used to look for the factor in a long Work (the furthest ones from the base and an even sample of the rest).
_SEARCH_SAMPLE = 40


def find_scale(model: str, poses: list[PortablePoint], tolerance_mm: float = DEFAULT_REACH_TOLERANCE_MM) -> ReachScale:
    """Same as _search_scale, but a long Work is searched with a sample and the factor found is then checked (and
    lowered, if need be) against every pose, so the result is always exact for the whole Work."""
    if len(poses) <= _SEARCH_SAMPLE:
        return _search_scale(model, poses, tolerance_mm)
    by_distance = sorted(range(len(poses)), key=lambda i: -(poses[i].x ** 2 + poses[i].y ** 2 + poses[i].z ** 2))
    chosen = set(by_distance[: _SEARCH_SAMPLE // 2])
    stride = max(1, len(poses) // (_SEARCH_SAMPLE // 2))
    chosen.update(range(0, len(poses), stride))
    found = _search_scale(model, [poses[i] for i in sorted(chosen)], tolerance_mm)
    steps = int(math.floor((1 - MIN_SCALE) / SCALE_STEP + 1e-9))
    factors = [round(1 - i * SCALE_STEP, 3) for i in range(steps + 1)]
    index = min(range(len(factors)), key=lambda i: abs(factors[i] - found.scale))
    while index < len(factors):
        if count_over(model, poses, tolerance_mm, factors[index], 0) == 0:
            return ReachScale(factors[index], True, 0)
        index += 1
    return ReachScale(found.scale, False, count_over(model, poses, tolerance_mm, found.scale))
