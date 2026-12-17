# =============================================================================
# HYDRA-UMC-SUITE - tests/test_render_viewport_offline.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""hydra_suite/render/viewport.py without a graphics card: OpenGL is a recording stand-in, the meshes are small boxes and the Qt context classes are doubles, so the pose,
camera, mesh-set and draw logic runs on any machine."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hydra_suite.render import viewport as vp  # noqa: E402


@dataclass(frozen=True)
class FakeSegment:
    name: str
    color: tuple = (0.1, 0.2, 0.3)
    pos: tuple = (0.0, 0.0, 0.0)
    rpy: tuple = (0.0, 0.0, 0.0)


class FakeGL:
    """Every OpenGL call is recorded; the status queries answer 'ok' unless a test flips them."""

    GL_TRUE, GL_FALSE = 1, 0

    def __init__(self):
        self.calls: list[str] = []
        self.compile_ok = True
        self.link_ok = True
        self._next = 0
        self.ctypes = mock.MagicMock()

    def __getattr__(self, name):
        if name.startswith("GL_"):
            return hash(name) & 0xFFFF

        def call(*args, **kwargs):
            self.calls.append(name)
            if name in ("glGenVertexArrays", "glGenBuffers", "glCreateShader", "glCreateProgram", "glGetUniformLocation"):
                self._next += 1
                return self._next
            if name == "glGetShaderiv":
                return self.compile_ok
            if name == "glGetProgramiv":
                return self.link_ok
            if name in ("glGetShaderInfoLog", "glGetProgramInfoLog"):
                return b"the log"
            return None

        return call

    def count(self, name: str) -> int:
        return self.calls.count(name)


@pytest.fixture
def fake(monkeypatch):
    gl = FakeGL()
    monkeypatch.setattr(vp, "gl", gl)
    box = vp.make_box_mesh(0.1, 0.1, 0.1)
    monkeypatch.setattr(vp, "load_link_set", lambda directory, files: {name: box for name in files})
    monkeypatch.setattr(vp, "load_part_colors", lambda directory: {"base.stl": "#ff0000"})
    monkeypatch.setattr(vp, "module_segment_mesh", lambda seg: box)
    monkeypatch.setattr(vp, "module_segments", lambda module_type, w, l, model_id=None: [FakeSegment(module_type), FakeSegment(module_type + "2", pos=(0.1, 0, 0))])
    monkeypatch.setattr(vp, "rack_segments", lambda rack: [FakeSegment("rack")])
    return gl


def renderer(resources=None):
    log = []
    r = vp.RobotGLRenderer(lambda: log.append("make"), lambda: log.append("done"), resources)
    r.log = log
    return r


def test_matrices():
    m = vp.perspective(60.0, 2.0, 0.1, 100.0)
    assert m.shape == (4, 4) and m[3, 2] == -1.0 and m[0, 0] == pytest.approx(m[1, 1] / 2.0)
    view = vp.look_at(np.array([0.0, 0.0, 5.0]), np.array([0.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]))
    assert view[2, 3] == pytest.approx(-5.0) and view[0, 0] == pytest.approx(1.0)


def test_mesh_buffer_lifecycle(fake):
    mesh = vp.make_box_mesh(1, 1, 1)
    buffer = vp.GLMeshBuffer(mesh)
    assert buffer.vertex_count == len(mesh.vertices)
    buffer.draw()
    buffer.release()
    assert fake.count("glDrawArrays") == 1 and fake.count("glDeleteBuffers") == 1 and fake.count("glDeleteVertexArrays") == 1


def test_pose_and_camera_state(fake):
    r = renderer()
    home = dict(vp.ROBOT_REGISTRY[vp.DEFAULT_MODEL].home_pose_deg)
    assert r.set_joints_deg(home) is False
    moved = dict(home, **{next(iter(home)): 12.5})
    assert r.set_joints_deg(moved) is True and r.set_joints_deg(moved) is False
    yaw, pitch = r._yaw, r._pitch
    r.orbit(10, 1000)
    assert r._yaw == yaw - 4.0 and r._pitch == 85.0
    r.orbit(0, -5000)
    assert r._pitch == -85.0
    before = r._target.copy()
    r.pan(10, 5)
    assert not np.allclose(before, r._target)
    r.zoom(1000.0)
    assert r._distance == 15.0
    r.zoom(0.0001)
    assert r._distance == 0.3
    assert r._camera_eye().shape == (3,)


def test_robot_model_switch_loads_meshes_once(fake):
    r = renderer()
    assert r.set_robot_model("nope") is False
    # before the context exists nothing is loaded
    assert r.set_robot_model("UR3e (6-DOF)") is True and not r._mesh_buffers_by_dir
    r.initialize_gl()
    assert "robots-6-dof/ur3e" in r._mesh_buffers_by_dir
    assert r.log.count("make") == r.log.count("done") >= 1
    uploads = fake.count("glBufferData")
    r.set_robot_model("UR3e (6-DOF)")
    assert fake.count("glBufferData") == uploads
    assert r.set_robot_model("AR3 (6-DOF)") is True and "robots-6-dof/ar3" in r._mesh_buffers_by_dir
    assert r.set_robot_model("Generic (6-DOF)") is True


def test_initialize_builds_the_program_once_per_context(fake):
    resources = vp.GLResources()
    first = renderer(resources)
    first.initialize_gl()
    compiled = fake.count("glCompileShader")
    assert compiled == 2 and fake.count("glLinkProgram") == 1 and fake.count("glDeleteShader") == 2
    second = renderer(resources)
    second.initialize_gl()
    assert fake.count("glCompileShader") == compiled
    assert second._program == first._program and len(second._generic_buffers) == len(vp.SEGMENTS)


def test_shader_errors_are_raised_with_the_log(fake):
    fake.compile_ok = False
    with pytest.raises(RuntimeError, match="(?s)Shader compile error.*the log"):
        renderer().initialize_gl()
    fake.compile_ok, fake.link_ok = True, False
    with pytest.raises(RuntimeError, match="Shader link error"):
        renderer().initialize_gl()


def test_resize_and_paint_before_and_after_init(fake):
    r = renderer()
    r.resize_gl(0, -5)
    assert (r._width, r._height) == (1, 1)
    r.paint_gl()
    assert fake.count("glClear") == 1 and fake.count("glUseProgram") == 0
    r.initialize_gl()
    r.resize_gl(400, 300)
    r.paint_gl()
    assert fake.count("glUseProgram") == 1 and fake.count("glDrawArrays") >= 7


@pytest.mark.parametrize("model", ["UR5e (6-DOF)", "AR4 (6-DOF)", "Generic (6-DOF)"])
def test_every_family_is_drawn(fake, model):
    r = renderer()
    r.initialize_gl()
    r.set_robot_model(model)
    fake.calls.clear()
    r.paint_gl()
    assert fake.count("glDrawArrays") >= 6


def test_unknown_model_and_unloaded_meshes_draw_nothing(fake):
    r = renderer()
    r.initialize_gl()
    r._model_name = "gone"
    fake.calls.clear()
    r.paint_gl()
    assert fake.count("glDrawArrays") == 0
    r._model_name = "UR5e (6-DOF)"
    r._mesh_buffers_by_dir.clear()
    r.paint_gl()
    assert fake.count("glDrawArrays") == 0


def test_link_colors(fake):
    r = renderer()
    r._part_colors_by_dir["d"] = {"a.stl": "#00ff00", "b.stl": "oops"}
    assert r._link_color("d", "a.stl", (1, 1, 1)) == pytest.approx((0.0, 1.0, 0.0))
    assert r._link_color("d", "b.stl", (1, 1, 1)) == (1, 1, 1)
    assert r._link_color("d", "none.stl", (2, 2, 2)) == (2, 2, 2)
    assert r._link_color("other", "a.stl", (3, 3, 3)) == (3, 3, 3)


def test_module_preview_before_and_after_the_context(fake):
    r = renderer()
    r.set_attached_module("heatedBed", 400, 300)
    assert r._pending_module_rebuild and r._module_segments_cache
    assert r._distance == pytest.approx(max(0.15, 0.4 * 2.2))
    r.initialize_gl()
    assert len(r._module_buffers) == 2 and not r._pending_module_rebuild
    fake.calls.clear()
    r.paint_gl()
    assert fake.count("glDrawArrays") == 2
    # the same module again changes nothing; another one replaces the buffers inside the context
    r.set_attached_module("heatedBed", 400, 300)
    assert fake.count("glDeleteBuffers") == 0
    r.set_attached_module("vacuumTable", 200, 200)
    assert fake.count("glDeleteBuffers") == 2 and r.log.count("make") == r.log.count("done")
    r.set_attached_module(None)
    assert r._module_segments_cache == []


def test_rack_module_frames_the_rack(fake, monkeypatch):
    monkeypatch.setattr(vp, "rack_geometry", lambda cfg: {"capacity": 10, "width": 200, "depth": 100})
    r = renderer()
    r.set_attached_module("rack", rack_config={"type": "Input"})
    assert r._target[1] == pytest.approx((10 * 10 + 40) / 1000 / 2)
    assert r._distance == pytest.approx(max(0.14, 0.22, 0.12) * 2.5)


def test_pnp_machine_modes(fake):
    r = renderer()
    r.set_attached_pnp("lumenPnP", 10, 20, 30, 1, 2)
    assert r._pending_pnp_mesh_load and r._pnp_pose == (10, 20, 30, 1, 2) and r._attached_module_type is None
    r.initialize_gl()
    assert not r._pending_pnp_mesh_load and "machine-pnp/lumenpnp" in r._mesh_buffers_by_dir
    assert "machine-pnp/lumenpnp" in r._machine_frames
    fake.calls.clear()
    r.paint_gl()
    assert fake.count("glDrawArrays") == len(vp.PNP_LINK_NAMES) + len(vp.PNP_STATIC_PART_OWNER)
    # a second machine of another kind frames itself from its own mesh set
    r.set_attached_pnp("juanenPnP")
    assert "machine-pnp/juanenpnp" in r._mesh_buffers_by_dir
    # leaving the mode
    r.set_attached_pnp(None)
    assert r._pnp_machine_type is None
    r._pnp_machine_type = "lumenPnP"
    r._mesh_buffers_by_dir.clear()
    fake.calls.clear()
    r.paint_gl()
    assert fake.count("glDrawArrays") == 0


def test_cnc_and_laser_modules_use_the_machine_path(fake):
    r = renderer()
    r.initialize_gl()
    r.set_attached_module("juanenCNC")
    assert r._pnp_machine_type == "juanenCNC" and "machine-cnc/juanencnc" in r._mesh_buffers_by_dir
    r.set_attached_module("juanenLaser")
    assert r._pnp_machine_type == "juanenLaser"


class FakeSurface:
    valid = True

    def setFormat(self, fmt):
        pass

    def create(self):
        pass

    def isValid(self):
        return FakeSurface.valid


class FakeContext:
    created = True

    def __init__(self):
        self.events = []

    def setFormat(self, fmt):
        pass

    def create(self):
        return FakeContext.created

    def makeCurrent(self, surface):
        self.events.append("make")

    def doneCurrent(self):
        self.events.append("done")


@pytest.fixture
def fake_qt(monkeypatch):
    FakeSurface.valid = True
    FakeContext.created = True
    monkeypatch.setattr(vp, "QOffscreenSurface", FakeSurface)
    monkeypatch.setattr(vp, "QOpenGLContext", FakeContext)
    monkeypatch.setattr(vp, "QSurfaceFormat", mock.MagicMock())
    vp.SharedGLContext.reset()
    yield
    vp.SharedGLContext.reset()


def test_shared_context_nests_and_is_unique(fake_qt):
    shared = vp.SharedGLContext.get()
    assert vp.SharedGLContext.get() is shared
    shared.make_current()
    shared.make_current()
    shared.done_current()
    assert shared._context.events == ["make"]
    shared.done_current()
    assert shared._context.events == ["make", "done"]
    vp.SharedGLContext.reset()
    assert vp.SharedGLContext.get() is not shared


def test_shared_context_failures(fake_qt):
    FakeSurface.valid = False
    with pytest.raises(RuntimeError, match="offscreen surface"):
        vp.SharedGLContext()
    FakeSurface.valid = True
    FakeContext.created = False
    with pytest.raises(RuntimeError, match="OpenGL context"):
        vp.SharedGLContext()


class FakeFbo:
    Attachment = mock.MagicMock()

    def __init__(self, width, height, fmt):
        self._size = mock.MagicMock()
        self._size.width.return_value = width
        self._size.height.return_value = height
        self.events = []

    def size(self):
        return self._size

    def bind(self):
        self.events.append("bind")

    def release(self):
        self.events.append("release")

    def toImage(self):
        return "image"


def test_offscreen_renderer(fake, fake_qt, monkeypatch):
    monkeypatch.setattr(vp, "QOpenGLFramebufferObject", FakeFbo)
    monkeypatch.setattr(vp, "QOpenGLFramebufferObjectFormat", mock.MagicMock())
    view = vp.OffscreenRobotRenderer()
    assert view._fbo is not None and view._renderer._gl_ready
    assert view.render() == "image"
    first = view._fbo
    view.resize(640, 480)
    assert view._fbo is first
    view.resize(0, 0)
    assert (view._width, view._height) == (1, 1) and view._fbo is not first
    view.set_joints_deg({"a": 1.0})
    view.set_robot_model("AR3 (6-DOF)")
    view.orbit(1, 1)
    view.pan(1, 1)
    view.zoom(0.5)
    view.set_attached_module("heatedBed", 100, 100)
    view.set_attached_pnp("lumenPnP", 1, 2, 3, 4, 5)
    assert view.render() == "image"
