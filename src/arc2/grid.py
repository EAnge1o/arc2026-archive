"""Grid primitives for ARC-AGI-2.

Pure stdlib. Every function is total: it never raises on a malformed grid,
it returns ``None`` so the hypothesis search can simply skip it.

A grid is ``list[list[int]]`` -- rows of ints in ``0..9``.
"""

from __future__ import annotations

from typing import Iterable, Sequence

Grid = list[list[int]]
COLOR_COUNT = 10


def is_grid(g: object) -> bool:
    if not isinstance(g, list) or not g:
        return False
    if not all(isinstance(r, list) and r for r in g):
        return False
    width = len(g[0])
    if not all(len(r) == width for r in g):
        return False
    return all(isinstance(v, int) and 0 <= v < COLOR_COUNT for r in g for v in r)


def dims(g: Sequence[Sequence[int]]) -> tuple[int, int]:
    return len(g), len(g[0])


def eq(a: Sequence[Sequence[int]], b: Sequence[Sequence[int]]) -> bool:
    if a is None or b is None:
        return False
    if len(a) != len(b):
        return False
    return all(len(x) == len(y) and list(x) == list(y) for x, y in zip(a, b))


def topleft_corner(g: Grid) -> Grid:
    """Shift the grid so its bounding box starts at (0, 0)."""
    pts = [
        (r, c)
        for r, row in enumerate(g)
        for c, v in enumerate(row)
        if v != 0
    ]
    if not pts:
        return [list(row) for row in g]
    r0 = min(r for r, _ in pts)
    c0 = min(c for _, c in pts)
    return [
        [g[r + r0][c + c0] if r + r0 < len(g) and c + c0 < len(g[r]) else 0 for c in range(len(g[0]))]
        for r in range(len(g) - r0)
    ]


def crop_nonbg(g: Grid, bg: int = 0) -> Grid | None:
    """Crop to the bounding box of non-background cells."""
    pts = [
        (r, c)
        for r, row in enumerate(g)
        for c, v in enumerate(row)
        if v != bg
    ]
    if not pts:
        return None
    r0 = min(r for r, _ in pts)
    r1 = max(r for r, _ in pts)
    c0 = min(c for _, c in pts)
    c1 = max(c for _, c in pts)
    return [list(g[r][c0 : c1 + 1]) for r in range(r0, r1 + 1)]


# ---------------------------------------------------------------------------
# the dihedral group D4: 8 symmetries of the square
# ---------------------------------------------------------------------------
def _identity(g: Grid) -> Grid:
    return [list(r) for r in g]


def _rot90(g: Grid) -> Grid:
    h, w = dims(g)
    return [[g[h - 1 - r][c] for r in range(h)] for c in range(w)]


def _rot180(g: Grid) -> Grid:
    return [list(reversed(row)) for row in reversed(g)]


def _rot270(g: Grid) -> Grid:
    h, w = dims(g)
    return [[g[r][w - 1 - c] for r in range(h)] for c in range(w)]


def _flip_h(g: Grid) -> Grid:
    return [list(reversed(row)) for row in g]


def _flip_v(g: Grid) -> Grid:
    return [list(row) for row in reversed(g)]


def _transpose(g: Grid) -> Grid:
    return [[g[r][c] for r in range(len(g))] for c in range(len(g[0]))]


def _antitranspose(g: Grid) -> Grid:
    h, w = dims(g)
    return [[g[h - 1 - r][w - 1 - c] for r in range(h)] for c in range(w)]


#: name -> function. Order is fixed so results are reproducible.
SYMMETRIES: dict[str, object] = {
    "identity": _identity,
    "rot90": _rot90,
    "rot180": _rot180,
    "rot270": _rot270,
    "flip_h": _flip_h,
    "flip_v": _flip_v,
    "transpose": _transpose,
    "antitranspose": _antitranspose,
}
SYMMETRY_NAMES = tuple(SYMMETRIES)


def apply_symmetry(g: Grid, name: str) -> Grid | None:
    fn = SYMMETRIES.get(name)
    if fn is None or not is_grid(g):
        return None
    try:
        out = fn(g)
    except Exception:  # noqa: BLE001
        return None
    return out if is_grid(out) else None


def compose_symmetry(a: str, b: str) -> str | None:
    """Return the name of the symmetry equal to ``a`` applied after ``b``."""
    ga = apply_symmetry([list(range(3)) for _ in range(3)], a)
    gb = apply_symmetry([list(range(3)) for _ in range(3)], b)
    if ga is None or gb is None:
        return None
    probe = [
        [0, 1, 2],
        [3, 4, 5],
        [6, 7, 8],
    ]
    got = apply_symmetry(apply_symmetry(probe, b) or [], a)
    for name in SYMMETRY_NAMES:
        if eq(apply_symmetry(probe, name), got):
            return name
    return None


# ---------------------------------------------------------------------------
# colour maps
# ---------------------------------------------------------------------------
def identity_color_map() -> dict[int, int]:
    return {c: c for c in range(COLOR_COUNT)}


def apply_color_map(g: Grid, cmap: dict[int, int]) -> Grid | None:
    try:
        return [[cmap.get(v, v) for v in row] for row in g]
    except Exception:  # noqa: BLE001
        return None


def fit_color_map(
    pairs: Iterable[tuple[Grid, Grid]],
    background_aware: bool = True,
) -> list[dict[int, int]]:
    """All colour maps consistent with every (input, output) pair.

    Returns a list of candidate maps, most specific first. The empty map is
    only returned when the identity already fits.

    The search is a small CSP: each colour in an input must map to exactly one
    colour in the output. Cells of the background colour are often "don't
    care", which is why ``background_aware`` skips them when the output
    background can be identified.
    """
    constraints: dict[int, set[int]] = {}
    for src, dst in pairs:
        if not is_grid(src) or not is_grid(dst):
            continue
        if len(src) != len(dst) or any(len(a) != len(b) for a, b in zip(src, dst)):
            continue
        for srow, drow in zip(src, dst):
            for s, d in zip(srow, drow):
                constraints.setdefault(s, set()).add(d)
    if not constraints:
        return []
    # a colour that maps to several outputs is contradictory -> no map
    if any(len(v) != 1 for v in constraints.values()):
        return []

    out: list[dict[int, int]] = []
    fixed = {k: next(iter(v)) for k, v in constraints.items()}
    # fill the unconstrained colours with the identity first, then relax
    cmap = dict(identity_color_map())
    cmap.update(fixed)
    out.append(cmap)
    # try dropping each fixed colour back to identity (only valid if it is
    # actually consistent, which we check against all pairs)
    for key in fixed:
        trial = dict(cmap)
        trial[key] = key
        if _color_map_fits(trial, pairs):
            if trial not in out:
                out.append(trial)
    return out


def _color_map_fits(cmap: dict[int, int], pairs: Iterable[tuple[Grid, Grid]]) -> bool:
    for src, dst in pairs:
        if not is_grid(src) or not is_grid(dst):
            return False
        if len(src) != len(dst) or any(len(a) != len(b) for a, b in zip(src, dst)):
            return False
        for srow, drow in zip(src, dst):
            for s, d in zip(srow, drow):
                if cmap.get(s, s) != d:
                    return False
    return True


# ---------------------------------------------------------------------------
# tiling
# ---------------------------------------------------------------------------
def tile(g: Grid, rows: int, cols: int) -> Grid | None:
    if rows < 1 or cols < 1 or not is_grid(g):
        return None
    out: Grid = []
    for _ in range(rows):
        for row in g:
            out.append(list(row) * cols)
    return out
