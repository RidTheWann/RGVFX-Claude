"""Tests for the numpy-only flipbook sheet packing core (Task 6)."""
import sys

import numpy as np
import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "plugins" / "rgvfx" / "skills" / "vfx-build" / "recipes" / "blender"))
import rgvfx_sheet  # noqa: E402


def _solid(value, size=16):
    frame = np.zeros((size, size, 4), dtype=np.float32)
    frame[..., 0] = value
    frame[..., 3] = 1.0
    return frame


def _cell(sheet, row, col, cell):
    return sheet[row * cell:(row + 1) * cell, col * cell:(col + 1) * cell]


def test_frame_order_top_left():
    frames = [_solid(i / 15) for i in range(16)]
    sheet = rgvfx_sheet.pack_frames(frames, grid=4, pad_px=2)
    assert sheet.shape == (64, 64, 4)
    centre = lambda r, c: _cell(sheet, r, c, 16)[8, 8, 0]
    assert centre(0, 0) == pytest.approx(0.0)
    assert centre(0, 1) == pytest.approx(1 / 15)
    assert centre(1, 0) == pytest.approx(4 / 15)
    assert centre(3, 3) == pytest.approx(1.0)


def test_padding_transparent():
    frames = [_solid(1.0) for _ in range(16)]
    sheet = rgvfx_sheet.pack_frames(frames, grid=4, pad_px=2)
    for row in range(4):
        for col in range(4):
            cell = _cell(sheet, row, col, 16)
            inner = np.zeros((16, 16), dtype=bool)
            inner[2:-2, 2:-2] = True
            assert np.all(cell[..., 3][~inner] == 0)
            assert np.all(cell[..., 3][inner] == 1)


def test_black_bg_is_opaque_with_black_padding():
    sheet = rgvfx_sheet.pack_frames([_solid(1.0)] * 3, grid=2, pad_px=2, bg="black")
    assert np.all(sheet[..., 3] == 1)
    cell = _cell(sheet, 0, 0, 16)
    assert cell[0, 0, 0] == 0 and cell[8, 8, 0] == 1
    assert np.all(_cell(sheet, 1, 1, 16)[..., :3] == 0)


def test_no_padding_keeps_frames():
    frames = [_solid(0.5) for _ in range(4)]
    sheet = rgvfx_sheet.pack_frames(frames, grid=2, pad_px=0)
    assert np.all(sheet[..., 3] == 1)


def test_missing_frames_are_transparent():
    sheet = rgvfx_sheet.pack_frames([_solid(1.0)] * 3, grid=2)
    assert np.all(_cell(sheet, 1, 1, 16) == 0)


def test_too_many_frames():
    with pytest.raises(ValueError):
        rgvfx_sheet.pack_frames([_solid(0.0)] * 17, grid=4)


@pytest.mark.parametrize("frames", [
    [],
    [np.zeros((16, 8, 4), dtype=np.float32)],
    [np.zeros((16, 16, 3), dtype=np.float32)],
    [_solid(0, 16), _solid(0, 8)],
])
def test_bad_frames_rejected(frames):
    with pytest.raises(ValueError):
        rgvfx_sheet.pack_frames(frames, grid=2)


def test_dilate_fills_rgb_not_alpha():
    img = np.zeros((32, 32, 4), dtype=np.float32)
    img[16, 16] = (1.0, 0.0, 0.0, 1.0)
    out = rgvfx_sheet.dilate_rgb(img, px=4)
    assert np.array_equal(out[..., 3], img[..., 3])
    assert out[16, 19, 0] == 1.0 and out[13, 16, 0] == 1.0 and out[16, 20, 0] == 1.0
    assert out[16, 22, 0] == 0.0 and out[10, 16, 0] == 0.0
    assert tuple(out[16, 16]) == (1.0, 0.0, 0.0, 1.0)
    assert img[16, 19, 0] == 0.0  # input untouched


def test_dilate_keeps_opaque_rgb():
    img = np.zeros((8, 8, 4), dtype=np.float32)
    img[2, 2] = (1.0, 0.0, 0.0, 1.0)
    img[2, 3] = (0.0, 1.0, 0.0, 0.5)
    out = rgvfx_sheet.dilate_rgb(img, px=2)
    assert tuple(out[2, 3]) == (0.0, 1.0, 0.0, 0.5)


def test_fit_report():
    size = 64
    yy, xx = np.mgrid[0:size, 0:size]
    disc = ((xx - 31.5) ** 2 + (yy - 31.5) ** 2) <= 16 ** 2
    frame = np.zeros((size, size, 4), dtype=np.float32)
    frame[disc] = 1.0
    report = rgvfx_sheet.fit_report([np.zeros_like(frame), frame])
    assert report["max_extent_fraction"] == pytest.approx(0.5, abs=0.04)
    assert rgvfx_sheet.fit_report([np.zeros_like(frame)])["max_extent_fraction"] == 0.0


def test_fit_report_black_background_uses_rgb():
    frame = np.zeros((32, 32, 4), dtype=np.float32)
    frame[..., 3] = 1.0  # opaque black background
    frame[8:24, 8:24, :3] = 1.0
    report = rgvfx_sheet.fit_report([frame], bg="black")
    assert report["max_extent_fraction"] == pytest.approx(0.5, abs=0.04)
