# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_readme_svg.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/_readme_svg.py: text widths, wrapping, the canvas that refuses a text that leaves its card, the XML check and the Edge screenshot (with the browser replaced)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import _readme_svg as K  # noqa: E402


def test_palette():
    assert K.palette("hydra")["colors"][0] == "#00E5FF"
    with pytest.raises(ValueError):
        K.palette("nope")


def test_text_width_by_kind_of_character():
    narrow = K.text_width("iii", 10)
    wide = K.text_width("WWW", 10)
    assert narrow < K.text_width("abc", 10) < wide
    assert K.text_width("ABC", 10) > K.text_width("abc", 10)
    assert K.text_width("123", 10) > narrow
    assert K.text_width("abc", 10, weight="700") > K.text_width("abc", 10)
    assert K.text_width("abc", 10, family=K.MONO) == pytest.approx(18.6)
    assert K.text_width("日本", 10) == 20.0
    assert K.text_width("ab", 10, spacing=2.0) == pytest.approx(K.text_width("ab", 10) + 4.0)


def test_wrap():
    assert K.wrap("one two three", 12, 1000) == ["one two three"]
    lines = K.wrap("alpha beta gamma delta", 12, 80)
    assert len(lines) == 2 and " ".join(lines) == "alpha beta gamma delta"
    with pytest.raises(ValueError):
        K.wrap("alpha beta gamma delta epsilon zeta", 12, 70, lines=2)
    with pytest.raises(ValueError):
        K.wrap("unbreakableunbreakableunbreakable", 12, 50)
    assert K.wrap("", 12, 50) == []


def test_canvas_accepts_a_clean_picture():
    canvas = K.Canvas(400, 200)
    canvas.text(50, 50, "Hello & <you>", 14, "#fff", tag="t", opacity=0.5, spacing=1.0)
    canvas.text(350, 100, "right", 12, "#fff", anchor="end", bound=(300, 80, 100, 40))
    canvas.text(200, 150, "mid", 12, "#fff", anchor="middle")
    canvas.text(10, 10, "", 12, "#fff")
    canvas.add("<rect/>")
    assert canvas.problems() == []
    svg = canvas.render("<svg>", "</svg>")
    assert "&amp;" in svg and "&lt;you&gt;" in svg and 'data-tag="t"' in svg and 'letter-spacing="1.0"' in svg and "<rect/>" in svg


def test_canvas_refuses_overflow_and_overlap():
    canvas = K.Canvas(200, 100)
    canvas.text(5, 50, "outside left", 12, "#fff")
    canvas.text(190, 50, "outside right", 12, "#fff")
    canvas.text(100, 120, "below", 12, "#fff")
    canvas.text(100, 20, "in a card that is too small", 12, "#fff", bound=(90, 0, 60, 30))
    problems = "\n".join(canvas.problems())
    assert "leaves the picture" in problems and "leaves its card" in problems
    overlap = K.Canvas(300, 100)
    overlap.text(50, 50, "first text", 14, "#fff")
    overlap.text(60, 52, "second text", 14, "#fff")
    assert "overlap" in "\n".join(overlap.problems())
    with pytest.raises(ValueError, match="does not fit"):
        overlap.render("<svg>")
    many = K.Canvas(300, 100)
    for i in range(15):
        many.text(50, 50, f"t{i}", 14, "#fff")
    with pytest.raises(ValueError, match="more"):
        many.render("<svg>")


def test_common_defs():
    pal = K.palette("armor")
    assert 'id="grid"' in K.common_defs(pal)
    assert 'id="grid"' not in K.common_defs(pal, grid=False)


GOOD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><title>t</title><desc>d</desc></svg>'


def test_validate_xml():
    assert K.validate_xml(GOOD).tag.endswith("svg")
    with pytest.raises(ValueError, match="not valid XML"):
        K.validate_xml("<svg")
    with pytest.raises(ValueError, match="not <svg>"):
        K.validate_xml("<html/>")
    with pytest.raises(ValueError, match="needs a <title> and a <desc>"):
        K.validate_xml('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>')
    with pytest.raises(ValueError, match="viewBox"):
        K.validate_xml('<svg xmlns="http://www.w3.org/2000/svg"><title>t</title><desc>d</desc></svg>')


def test_find_edge(tmp_path, monkeypatch):
    fake = tmp_path / "edge.exe"
    fake.write_text("x", encoding="utf-8")
    monkeypatch.setenv("EDGE_PATH", str(fake))
    assert K.find_edge() == str(fake)
    monkeypatch.delenv("EDGE_PATH")
    monkeypatch.setattr(K, "EDGE_PATHS", ())
    monkeypatch.setattr(K.shutil, "which", lambda name: "/usr/bin/msedge")
    assert K.find_edge() == "/usr/bin/msedge"


def test_render_png_without_edge(tmp_path, monkeypatch):
    monkeypatch.setattr(K, "find_edge", lambda: None)
    assert K.render_png(tmp_path / "a.svg", tmp_path / "a.png", 10, 10) is False


def test_render_png_with_a_fake_browser(tmp_path, monkeypatch):
    svg = tmp_path / "a.svg"
    svg.write_text(GOOD, encoding="utf-8")
    png = tmp_path / "out" / "a.png"
    monkeypatch.setattr(K, "find_edge", lambda: "edge")
    monkeypatch.setattr(K.time, "sleep", lambda s: None)

    def shoot(command, **kwargs):
        target = next(a for a in command if a.startswith("--screenshot=")).split("=", 1)[1]
        Path(target).write_bytes(b"png")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(K.subprocess, "run", shoot)
    assert K.render_png(svg, png, 10, 10) is True
    # an old picture is removed first and a browser that writes nothing is a failure
    monkeypatch.setattr(K.subprocess, "run", lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
    assert K.render_png(svg, png, 10, 10) is False

    def broken(command, **kwargs):
        raise subprocess.TimeoutExpired(command, 1)

    monkeypatch.setattr(K.subprocess, "run", broken)
    assert K.render_png(svg, png, 10, 10) is False


def test_normalise():
    assert K.normalise("a\r\nb") == "a\nb"
