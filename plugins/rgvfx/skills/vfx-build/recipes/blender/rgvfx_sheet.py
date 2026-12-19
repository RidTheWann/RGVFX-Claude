"""Flipbook sheet packing for RGVFX (numpy only: no bpy, no PIL).

Frames are H x W x 4 float arrays in 0..1 with rows stored top-down
(row 0 is the top of the image). Frame 0 lands in the top-left cell and
frames run row-major, which is the order Roblox flipbooks play in.
"""

import numpy as np

ALPHA_EPS = 1.0 / 255.0


def _check_frames(frames):
    if not frames:
        raise ValueError("no frames to pack")
    shape = frames[0].shape
    if len(shape) != 3 or shape[2] != 4 or shape[0] != shape[1]:
        raise ValueError(f"frames must be square RGBA arrays, got shape {shape}")
    for i, frame in enumerate(frames):
        if frame.shape != shape:
            raise ValueError(f"frame {i} has shape {frame.shape}, expected {shape}")
    return shape[0]


def pack_frames(frames, grid, pad_px=2, bg="rgba"):
    """Pack square RGBA frames into a grid x grid sheet.

    The cell size is the frame size (no resampling), so the sheet is
    (grid * cell) pixels square. The outer ``pad_px`` border of every cell
    gets alpha 0 so neighbouring frames cannot bleed into each other when
    the texture is filtered. Unused cells stay fully transparent.

    With ``bg="black"`` (additive sheets on opaque black) the whole sheet is
    opaque and the padding border is painted black instead.
    """
    cell = _check_frames(frames)
    if grid < 1:
        raise ValueError("grid must be >= 1")
    if len(frames) > grid * grid:
        raise ValueError(f"{len(frames)} frames do not fit a {grid}x{grid} grid")
    if pad_px < 0 or 2 * pad_px >= cell:
        raise ValueError(f"pad_px={pad_px} leaves no room in a {cell}px cell")

    sheet = np.zeros((grid * cell, grid * cell, 4), dtype=np.float32)
    for i, frame in enumerate(frames):
        row, col = divmod(i, grid)
        tile = np.clip(np.asarray(frame, dtype=np.float32), 0.0, 1.0).copy()
        if pad_px:
            border = np.ones((cell, cell), dtype=bool)
            border[pad_px:-pad_px, pad_px:-pad_px] = False
            tile[border] = 0.0
        sheet[row * cell:(row + 1) * cell, col * cell:(col + 1) * cell] = tile
    if bg == "black":
        sheet[..., 3] = 1.0
    return sheet


def dilate_rgb(img, px=4):
    """Bleed RGB from visible pixels into fully transparent ones.

    Stops dark fringes when the engine filters across the alpha edge.
    Runs ``px`` passes; each pass fills transparent pixels that touch a
    filled pixel (4-neighbourhood) with the mean RGB of those neighbours.
    Alpha and the RGB of visible pixels are never changed.
    """
    out = np.array(img, dtype=np.float32, copy=True)
    filled = out[..., 3] > 0.0
    rgb = out[..., :3]
    for _ in range(max(0, int(px))):
        if filled.all() or not filled.any():
            break
        total = np.zeros_like(rgb)
        count = np.zeros(filled.shape, dtype=np.float32)
        weighted = rgb * filled[..., None]
        # Shift the filled mask and colours one pixel in each direction.
        total[1:, :] += weighted[:-1, :]
        count[1:, :] += filled[:-1, :]
        total[:-1, :] += weighted[1:, :]
        count[:-1, :] += filled[1:, :]
        total[:, 1:] += weighted[:, :-1]
        count[:, 1:] += filled[:, :-1]
        total[:, :-1] += weighted[:, 1:]
        count[:, :-1] += filled[:, 1:]
        grow = (~filled) & (count > 0)
        rgb[grow] = total[grow] / count[grow][:, None]
        filled = filled | grow
    return out


def fit_report(frames, bg="rgba"):
    """Report how much of the cell the content uses.

    ``max_extent_fraction`` is the largest bounding-box side of visible
    content over all frames, divided by the frame size. For ``bg="black"``
    sheets (opaque black background, additive use) visibility is judged
    from RGB instead of alpha.
    """
    size = _check_frames(frames)
    worst = 0.0
    for frame in frames:
        frame = np.asarray(frame)
        if bg == "black":
            visible = frame[..., :3].max(axis=2) > ALPHA_EPS
        else:
            visible = frame[..., 3] > ALPHA_EPS
        if not visible.any():
            continue
        rows = np.flatnonzero(visible.any(axis=1))
        cols = np.flatnonzero(visible.any(axis=0))
        extent = max(rows[-1] - rows[0] + 1, cols[-1] - cols[0] + 1)
        worst = max(worst, extent / size)
    return {"max_extent_fraction": float(worst), "frame_px": int(size),
            "frames": len(frames)}
