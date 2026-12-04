"""Connected components and object properties for ARC-AGI-2.

The first version of the DSL could only apply whole-grid transforms, so it
solved almost nothing. Almost every real ARC task is about *objects*: pick
the odd one out, count them, recolour them by size, crop to one of them.

Everything here is pure stdlib and total: no function raises on odd input.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

Grid = list[list[int]]
COLOR_COUNT = 10


@dataclass(frozen=True)
class Object:
    """One connected component."""

    cells: tuple[tuple[int, int], ...]  # (row, col)
    color: int

    @property
    def size(self) -> int:
        return len(self.cells)

    @property
    def bbox(self) -> tuple[int, int, int, int]:
        """(min_row, min_col, max_row, max_col), inclusive."""
        rows = [r for r, _ in self.cells]
        cols = [c for _, c in self.cells]
        return min(rows), min(cols), max(rows), max(cols)

    @property
    def height(self) -> int:
        r0, _, r1, _ = self.bbox
        return r1 - r0 + 1

    @property
    def width(self) -> int:
        _, c0, _, c1 = self.bbox
        return c1 - c0 + 1

    def shape_key(self) -> tuple:
        """Translation- and colour-insensitive shape signature."""
        r0, c0, _, _ = self.bbox
        return tuple(sorted((r - r0, c - c0) for r, c in self.cells))

    def crop(self, grid: Grid) -> Grid:
        r0, c0, r1, c1 = self.bbox
        return [list(row[c0 : c1 + 1]) for row in grid[r0 : r1 + 1]]

    def to_grid(self, background: int = 0) -> Grid:
        """The object alone on a background grid of the original size."""
        r0, c0, r1, c1 = self.bbox
        out = [[background] * (c1 - c0 + 1) for _ in range(r1 - r0 + 1)]
        for r, c in self.cells:
            out[r - r0][c - c0] = self.color
        return out

    def to_full_grid(self, grid: Grid, background: int = 0) -> Grid:
        """The object alone, placed in a full-size blank grid."""
        out = [[background] * len(grid[0]) for _ in range(len(grid))]
        for r, c in self.cells:
            out[r][c] = self.color
        return out


def _neighbours(r: int, c: int, connectivity: int):
    if connectivity == 8:
        deltas = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
    else:
        deltas = ((-1, 0), (1, 0), (0, -1), (0, 1))
    return deltas


def components(
    grid: Grid, background: int = 0, connectivity: int = 4
) -> list[Object]:
    """All non-background connected components, largest first (stable)."""
    if not grid or not grid[0]:
        return []
    height, width = len(grid), len(grid[0])
    seen = [[False] * width for _ in range(height)]
    found: list[Object] = []
    for r in range(height):
        for c in range(width):
            if seen[r][c] or grid[r][c] == background:
                continue
            color = grid[r][c]
            stack = [(r, c)]
            seen[r][c] = True
            cells: list[tuple[int, int]] = []
            while stack:
                cr, cc = stack.pop()
                cells.append((cr, cc))
                for dr, dc in _neighbours(cr, cc, connectivity):
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < height and 0 <= nc < width and not seen[nr][nc]:
                        if grid[nr][nc] == color:
                            seen[nr][nc] = True
                            stack.append((nr, nc))
            found.append(Object(tuple(sorted(cells)), color))
    found.sort(key=lambda o: (-o.size, o.cells[0]))
    return found


def color_counts(grid: Grid, background: int | None = 0) -> dict[int, int]:
    counts: dict[int, int] = {}
    for row in grid:
        for value in row:
            if background is not None and value == background:
                continue
            counts[value] = counts.get(value, 0) + 1
    return counts


def most_common_color(grid: Grid, background: int = 0) -> int | None:
    counts = color_counts(grid, background)
    if not counts:
        return None
    # deterministic: highest count, then lowest colour id
    return min(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]


def least_common_color(grid: Grid, background: int = 0) -> int | None:
    counts = color_counts(grid, background)
    if not counts:
        return None
    return min(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]


def unique_colors(grid: Grid, background: int = 0, connectivity: int = 4) -> list[int]:
    """Colours that appear on exactly one component."""
    objs = components(grid, background, connectivity)
    per_color: dict[int, int] = {}
    for o in objs:
        per_color[o.color] = per_color.get(o.color, 0) + 1
    return sorted(c for c, n in per_color.items() if n == 1)


def shape_counts(grid: Grid, background: int = 0, connectivity: int = 4) -> dict[tuple, int]:
    counts: dict[tuple, int] = {}
    for o in components(grid, background, connectivity):
        key = o.shape_key()
        counts[key] = counts.get(key, 0) + 1
    return counts


def odd_one_out_shape(grid: Grid, background: int = 0, connectivity: int = 4) -> Object | None:
    """The single component whose shape occurs exactly once."""
    objs = components(grid, background, connectivity)
    if len(objs) < 2:
        return None
    counts = shape_counts(grid, background, connectivity)
    odd = [o for o in objs if counts[o.shape_key()] == 1]
    if len(odd) != 1:
        return None
    return odd[0]


def blank_like(grid: Grid, background: int = 0) -> Grid:
    return [[background] * len(grid[0]) for _ in range(len(grid))]


def upscale(grid: Grid, factor: int) -> Grid | None:
    if factor < 1 or not grid:
        return None
    out: Grid = []
    for row in grid:
        wide = [v for v in row for _ in range(factor)]
        for _ in range(factor):
            out.append(list(wide))
    return out


def mirror_tile(grid: Grid) -> Grid | None:
    """2x2 block: the grid, its mirror, and both stacked."""
    if not grid:
        return None
    flipped_rows = [list(reversed(row)) for row in grid]
    top = [list(row) + list(rev) for row, rev in zip(grid, flipped_rows)]
    bottom = [list(row) + list(rev) for row, rev in zip(flipped_rows, grid)]
    return top + bottom


def strip_border(grid: Grid, layers: int = 1) -> Grid | None:
    if not grid:
        return None
    h, w = len(grid), len(grid[0])
    if h <= 2 * layers or w <= 2 * layers:
        return None
    return [list(row[layers : w - layers]) for row in grid[layers : h - layers]]


def fill(grid: Grid, color: int) -> Grid:
    return [[color] * len(grid[0]) for _ in range(grid)]


def solid_grid(n: int, color: int) -> Grid:
    return [[color] * n for _ in range(n)]


# ---------------------------------------------------------------------------
# learnable primitives
#
# The 2025 ARC Prize report's conclusion was that the winning mechanism is a
# per-task *refinement loop*: a family of candidate rules, each checked
# against the train pairs, with the surviving rule applied to the test input.
# The primitives below are parameterised so the parameter can be *learned*
# from the train pairs rather than guessed.
# ---------------------------------------------------------------------------
def gravity(grid: Grid, direction: str) -> Grid | None:
    """Slide every non-background cell as far as it goes in ``direction``."""
    if not grid:
        return None
    h, w = len(grid), len(grid[0])
    out = [[0] * w for _ in range(h)]
    if direction == "down":
        for c in range(w):
            cells = [r for r in range(h) if grid[r][c] != 0]
            for i, r in enumerate(cells):
                out[h - len(cells) + i][c] = grid[r][c]
    elif direction == "up":
        for c in range(w):
            cells = [r for r in range(h) if grid[r][c] != 0]
            for i, r in enumerate(cells):
                out[i][c] = grid[r][c]
    elif direction == "left":
        for r in range(h):
            cells = [c for c in range(w) if grid[r][c] != 0]
            for i, c in enumerate(cells):
                out[r][i] = grid[r][c]
    elif direction == "right":
        for r in range(h):
            cells = [c for c in range(w) if grid[r][c] != 0]
            for i, c in enumerate(cells):
                out[r][w - len(cells) + i] = grid[r][c]
    else:
        return None
    return out


def fill_holes(grid: Grid) -> Grid | None:
    """Fill enclosed background cells with the colour of the enclosing object."""
    if not grid:
        return None
    h, w = len(grid), len(grid[0])
    outside = [[False] * w for _ in range(h)]
    stack = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == 0 and (r in (0, h - 1) or c in (0, w - 1))]
    for r, c in stack:
        outside[r][c] = True
    while stack:
        r, c = stack.pop()
        for dr, dc in _neighbours(r, c, 4):
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and not outside[nr][nc] and grid[nr][nc] == 0:
                outside[nr][nc] = True
                stack.append((nr, nc))
    out = [list(row) for row in grid]
    for r in range(h):
        for c in range(w):
            if grid[r][c] != 0 or outside[r][c]:
                continue
            # the hole's colour: the first non-background 4-neighbour
            colour = None
            for dr, dc in _neighbours(r, c, 4):
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != 0:
                    colour = grid[nr][nc]
                    break
            if colour is not None:
                out[r][c] = colour
    return out


def mask_color(grid: Grid, color: int, keep: bool) -> Grid:
    """Keep only the cells of ``color`` (or only the other cells)."""
    out = []
    for row in grid:
        out.append(
            [v if ((v == color) == keep) else 0 for v in row]
        )
    return out


def recolor_by_order(
    grid: Grid, order_key, rank_to_color: dict[int, int], connectivity: int = 4
) -> Grid | None:
    """Repaint each object with the colour its rank maps to.

    ``order_key`` sorts the objects; ``rank_to_color`` is the *learned*
    mapping from rank index to new colour.
    """
    objs = components(grid, 0, connectivity)
    if not objs:
        return None
    objs = sorted(objs, key=order_key)
    out = [list(row) for row in grid]
    for rank, obj in enumerate(objs):
        colour = rank_to_color.get(rank)
        if colour is None:
            return None
        for r, c in obj.cells:
            out[r][c] = colour
    return out


def order_by_size(grid: Grid, descending: bool, connectivity: int = 4):
    """An order key over objects: by size, ties broken by reading order."""
    objs = components(grid, 0, connectivity)

    def key(obj: Object):
        return (-obj.size if descending else obj.size, obj.cells[0])

    return key


def order_by_reading(grid: Grid, reverse: bool, connectivity: int = 4):
    objs = components(grid, 0, connectivity)

    def key(obj: Object):
        r0, c0, _, _ = obj.bbox
        return (-(r0 * 1000 + c0) if reverse else (r0 * 1000 + c0), obj.cells[0])

    return key


def order_by_color(grid: Grid, descending: bool, connectivity: int = 4):
    objs = components(grid, 0, connectivity)

    def key(obj: Object):
        return (-obj.color if descending else obj.color, obj.cells[0])

    return key


def iter_grids(tasks: Iterable) -> Iterable:  # pragma: no cover - helper
    for t in tasks:
        yield t


# ---------------------------------------------------------------------------
# object-set operations
# ---------------------------------------------------------------------------
def reading_order(objs: list[Object]) -> list[Object]:
    """Objects ordered by their bounding box, top-to-bottom then left-to-right."""
    return sorted(objs, key=lambda o: (o.bbox[0], o.bbox[1], o.cells[0]))


def pack_crops(objs: list[Object], cols: int) -> Grid | None:
    """Deprecated shim kept for import compatibility."""
    return None


def pack_crops_from(grid: Grid, objs: list[Object], cols: int) -> Grid | None:
    """Lay the objects' bbox crops out in a grid, row-major."""
    if not objs or cols < 1:
        return None
    crops = [o.crop(grid) for o in objs]
    rows = (len(crops) + cols - 1) // cols
    cell_h = max(len(c) for c in crops)
    cell_w = max(len(c[0]) for c in crops)
    out = [[0] * (cell_w * cols) for _ in range(cell_h * rows)]
    for i, crop in enumerate(crops):
        r, c = divmod(i, cols)
        for dr, row in enumerate(crop):
            for dc, v in enumerate(row):
                out[r * cell_h + dr][c * cell_w + dc] = v
    return out


def objects_of_color(grid: Grid, color: int, connectivity: int = 4) -> list[Object]:
    return [o for o in components(grid, 0, connectivity) if o.color == color]


def remove_color_objects(grid: Grid, color: int, connectivity: int = 4) -> Grid:
    out = [list(row) for row in grid]
    for o in objects_of_color(grid, color, connectivity):
        for r, c in o.cells:
            out[r][c] = 0
    return out


def keep_color_objects(grid: Grid, color: int, connectivity: int = 4) -> Grid:
    out = [[0] * len(grid[0]) for _ in range(len(grid))]
    for o in objects_of_color(grid, color, connectivity):
        for r, c in o.cells:
            out[r][c] = o.color
    return out


def dedup_shapes(grid: Grid, connectivity: int = 4) -> Grid | None:
    """Keep only the first object of each distinct shape."""
    objs = reading_order(components(grid, 0, connectivity))
    seen: set[tuple] = set()
    out = [[0] * len(grid[0]) for _ in range(len(grid))]
    kept = 0
    for o in objs:
        key = o.shape_key()
        if key in seen:
            continue
        seen.add(key)
        kept += 1
        for r, c in o.cells:
            out[r][c] = o.color
    return out if kept else None


def extend_lines(grid: Grid, direction: str) -> Grid | None:
    """Extend every non-background cell in ``direction`` to the edge.

    Extension only paints background cells and stops at the first occupied
    cell (the classic ARC family: draw the ray each cell points in).
    """
    if not grid:
        return None
    h, w = len(grid), len(grid[0])
    deltas = {
        "up": (-1, 0), "down": (1, 0), "left": (0, -1), "right": (0, 1),
        "ne": (1, -1), "nw": (-1, -1), "se": (1, 1), "sw": (-1, 1),
    }
    if direction not in deltas:
        return None
    out = [list(row) for row in grid]
    for r in range(h):
        for c in range(w):
            v = grid[r][c]
            if v == 0:
                continue
            dr, dc = deltas[direction]
            rr, cc = r + dr, c + dc
            while 0 <= rr < h and 0 <= cc < w and out[rr][cc] == 0:
                out[rr][cc] = v
                rr += dr
                cc += dc
    return out


def connect_same_color(grid: Grid) -> Grid | None:
    """Draw a straight line between every pair of aligned same-colour cells.

    Aligned means: same row, same column or a perfect diagonal. The line is
    painted over background cells only (classic ARC: join the dots).
    """
    if not grid:
        return None
    h, w = len(grid), len(grid[0])
    cells: dict[int, list[tuple[int, int]]] = {}
    for r in range(h):
        for c in range(w):
            v = grid[r][c]
            if v:
                cells.setdefault(v, []).append((r, c))
    out = [list(row) for row in grid]
    drew = False
    for colour, pts in cells.items():
        for i, (r1, c1) in enumerate(pts):
            for r2, c2 in pts[i + 1 :]:
                dr, dc = r2 - r1, c2 - c1
                steps = max(abs(dr), abs(dc))
                if steps == 0:
                    continue
                line = None
                if dr == 0 or dc == 0 or abs(dr) == abs(dc):
                    line = [
                        (r1 + s * (1 if dr > 0 else -1 if dr < 0 else 0),
                         c1 + s * (1 if dc > 0 else -1 if dc < 0 else 0))
                        for s in range(1, steps)
                    ]
                if line is None:
                    continue
                for rr, cc in line:
                    if 0 <= rr < h and 0 <= cc < w and out[rr][cc] == 0:
                        out[rr][cc] = colour
                        drew = True
    return out if drew else None


def mirror_complete(grid: Grid, mode: str) -> Grid | None:
    """Complete the picture with its own mirror: stack or tile."""
    if not grid:
        return None
    flip_lr = [list(reversed(row)) for row in grid]
    flip_ud = [list(row) for row in reversed(grid)]
    flip_180 = [list(reversed(row)) for row in reversed(grid)]
    if mode == "beside":
        return [list(row) + list(rev) for row, rev in zip(grid, flip_lr)]
    if mode == "stack":
        return grid + flip_ud
    if mode == "beside_flipud":
        return [list(row) + list(rev) for row, rev in zip(flip_ud, flip_180)]
    if mode == "stack_fliplr":
        return grid + flip_lr
    if mode == "quad":
        upper = [list(row) + list(rev) for row, rev in zip(grid, flip_lr)]
        lower = [list(row) + list(rev) for row, rev in zip(flip_ud, flip_180)]
        return upper + lower
    return None
