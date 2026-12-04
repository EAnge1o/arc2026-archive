"""Hypothesis search for ARC-AGI-2.

The unit of work is a **hypothesis**: a candidate rule that maps a train input
grid to a train output grid. A hypothesis is *kept* only if it reproduces every
train pair exactly; the surviving hypotheses are then applied to the test input
to produce predictions.

Why search-and-verify instead of one-shot prediction: the 2025 ARC Prize
technical report identified the per-task refinement loop as the defining
mechanism of that competition. This module is the deterministic skeleton of
that loop -- the part that is cheap, exact and reproducible. Later stages plug
a program-synthesis proposer into the same interface instead of replacing it.

Extending the DSL means adding one family below and registering it in
``FAMILIES``. Nothing else has to change.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence

from . import grid as G
from . import objects as O

Grid = G.Grid
Pair = tuple[Grid, Grid]

#: a hypothesis is (train pair) -> predicted output grid, or None if not applicable
Rule = Callable[[Grid], Grid | None]


@dataclass
class Hypothesis:
    """One candidate rule plus the metadata needed to explain it."""

    family: str
    rule: Rule
    detail: str = ""
    #: alternative predictions, most-preferred first (we get 2 attempts per task)
    alternates: list[Grid] = field(default_factory=list)

    def predict(self, test_input: Grid) -> list[Grid]:
        out: list[Grid] = []
        try:
            primary = self.rule(test_input)
        except Exception:  # noqa: BLE001
            primary = None
        if primary is not None and G.is_grid(primary):
            out.append(primary)
        for alt in self.alternates:
            if G.is_grid(alt) and not any(G.eq(alt, x) for x in out):
                out.append(alt)
        return out


@dataclass
class Task:
    task_id: str
    train: list[Pair]
    test: list[Grid]
    #: ground-truth test outputs, when the task file ships labels (evaluation
    #: sets do; the hidden challenge file does not)
    test_outputs: list[Grid] = field(default_factory=list)


# ---------------------------------------------------------------------------
# families
# ---------------------------------------------------------------------------
def _family_symmetry_color(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = colour_map(symmetry(input))"""
    for sname in G.SYMMETRY_NAMES:
        sym_pairs = []
        for src, dst in train:
            s = G.apply_symmetry(src, sname)
            if s is None:
                break
            sym_pairs.append((s, dst))
        else:
            for cmap in G.fit_color_map(sym_pairs):
                def rule(x: Grid, _s: str = sname, _c: dict = cmap) -> Grid | None:
                    s = G.apply_symmetry(x, _s)
                    if s is None:
                        return None
                    return G.apply_color_map(s, _c)

                detail = f"sym={sname} cmap={_compact(cmap)}"
                yield Hypothesis(family="symmetry_color", rule=rule, detail=detail)


def _family_color_only(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = colour_map(input)"""
    for cmap in G.fit_color_map(train):
        def rule(x: Grid, _c: dict = cmap) -> Grid | None:
            return G.apply_color_map(x, _c)

        yield Hypothesis(
            family="color_only",
            rule=rule,
            detail=f"cmap={_compact(cmap)}",
        )


def _family_crop_color(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = colour_map(crop_non_background(input))"""
    for cmap in G.fit_color_map(train):
        def rule(x: Grid, _c: dict = cmap) -> Grid | None:
            cropped = G.crop_nonbg(x)
            if cropped is None:
                return None
            return G.apply_color_map(cropped, _c)

        yield Hypothesis(
            family="crop_color",
            rule=rule,
            detail=f"cmap={_compact(cmap)}",
        )


def _family_topleft_color(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = colour_map(shift_to_origin(input))"""
    for cmap in G.fit_color_map(train):
        def rule(x: Grid, _c: dict = cmap) -> Grid | None:
            return G.apply_color_map(G.topleft_corner(x), _c)

        yield Hypothesis(
            family="topleft_color",
            rule=rule,
            detail=f"cmap={_compact(cmap)}",
        )


def _family_tiled(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = colour_map(tile(input, r, c)) for small r, c"""
    for rows in (1, 2, 3):
        for cols in (1, 2, 3):
            if rows == 1 and cols == 1:
                continue
            tiled = []
            for src, dst in train:
                t = G.tile(src, rows, cols)
                if t is None:
                    break
                tiled.append((t, dst))
            else:
                for cmap in G.fit_color_map(tiled):
                    def rule(x: Grid, _r: int = rows, _c: int = cols, _m: dict = cmap) -> Grid | None:
                        t = G.tile(x, _r, _c)
                        if t is None:
                            return None
                        return G.apply_color_map(t, _m)

                    yield Hypothesis(
                        family="tiled",
                        rule=rule,
                        detail=f"tile={rows}x{cols} cmap={_compact(cmap)}",
                    )


def _family_identity(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = input"""
    if train and all(G.eq(src, dst) for src, dst in train):
        def rule(x: Grid) -> Grid | None:
            return [list(r) for r in x]

        yield Hypothesis(family="identity", rule=rule, detail="copy")


# ---------------------------------------------------------------------------
# object-level families
#
# These are the ones that actually matter: almost every ARC task is about
# picking an object out, counting objects, or transforming each object.
# ---------------------------------------------------------------------------
def _selectors() -> list[tuple[str, Callable[[Grid], O.Object | None]]]:
    """(name, pick-one-object-from-grid) selectors, deterministic."""

    def by_unique_color(g: Grid) -> O.Object | None:
        objs = O.components(g)
        uniq = O.unique_colors(g)
        if len(uniq) != 1:
            return None
        for o in objs:
            if o.color == uniq[0]:
                return o
        return None

    def by_largest(g: Grid) -> O.Object | None:
        objs = O.components(g)
        return objs[0] if objs else None

    def by_smallest(g: Grid) -> O.Object | None:
        objs = O.components(g)
        return objs[-1] if objs else None

    def by_most_common_color(g: Grid) -> O.Object | None:
        color = O.most_common_color(g)
        if color is None:
            return None
        objs = [o for o in O.components(g) if o.color == color]
        return objs[0] if objs else None

    def by_least_common_color(g: Grid) -> O.Object | None:
        color = O.least_common_color(g)
        if color is None:
            return None
        objs = [o for o in O.components(g) if o.color == color]
        return objs[0] if objs else None

    def by_odd_shape(g: Grid) -> O.Object | None:
        return O.odd_one_out_shape(g)

    def by_odd_shape_8(g: Grid) -> O.Object | None:
        return O.odd_one_out_shape(g, connectivity=8)

    def by_only_object(g: Grid) -> O.Object | None:
        objs = O.components(g)
        return objs[0] if len(objs) == 1 else None

    return [
        ("unique_color", by_unique_color),
        ("largest", by_largest),
        ("smallest", by_smallest),
        ("most_common_color", by_most_common_color),
        ("least_common_color", by_least_common_color),
        ("odd_shape", by_odd_shape),
        ("odd_shape8", by_odd_shape_8),
        ("only_object", by_only_object),
    ]


def _family_select_object(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = one selected object alone on a background grid."""
    for name, pick in _selectors():
        def rule(x: Grid, _pick=pick) -> Grid | None:
            obj = _pick(x)
            if obj is None:
                return None
            return obj.to_full_grid(x)

        yield Hypothesis(family="select_object", rule=rule, detail=name)


def _family_object_bbox(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the bounding box of one selected object."""
    for name, pick in _selectors():
        def rule(x: Grid, _pick=pick) -> Grid | None:
            obj = _pick(x)
            if obj is None:
                return None
            return obj.crop(x)

        yield Hypothesis(family="object_bbox", rule=rule, detail=name)


def _family_keep_one_object(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the grid with everything except one object removed."""
    for name, pick in _selectors():
        def rule(x: Grid, _pick=pick) -> Grid | None:
            obj = _pick(x)
            if obj is None:
                return None
            keep = set(obj.cells)
            out = [list(r) for r in x]
            for r, row in enumerate(x):
                for c, v in enumerate(row):
                    if v != 0 and (r, c) not in keep:
                        out[r][c] = 0
            return out

        yield Hypothesis(family="keep_one_object", rule=rule, detail=name)


def _family_count_to_grid(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = an N x N grid, N = number of objects (or of cells of a colour)."""
    def by_objects(x: Grid) -> Grid | None:
        n = len(O.components(x))
        if n < 1 or n > 30:
            return None
        color = O.most_common_color(x) or 0
        return O.solid_grid(n, color)

    def by_largest_object_size(x: Grid) -> Grid | None:
        objs = O.components(x)
        if not objs:
            return None
        n = objs[0].size
        if n < 1 or n > 30:
            return None
        color = O.most_common_color(x) or 0
        return O.solid_grid(n, color)

    def by_color_cell_count(x: Grid) -> Grid | None:
        color = O.most_common_color(x)
        if color is None:
            return None
        n = O.color_counts(x).get(color, 0)
        if n < 1 or n > 30:
            return None
        return O.solid_grid(n, color)

    for name, fn in (
        ("n_objects", by_objects),
        ("largest_size", by_largest_object_size),
        ("n_cells_of_color", by_color_cell_count),
    ):
        yield Hypothesis(family="count_to_grid", rule=fn, detail=name)


def _family_fill(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the whole grid filled with one colour."""
    def by_most_common(x: Grid) -> Grid | None:
        color = O.most_common_color(x)
        if color is None:
            return None
        return O.fill(x, color)

    def by_least_common(x: Grid) -> Grid | None:
        color = O.least_common_color(x)
        if color is None:
            return None
        return O.fill(x, color)

    yield Hypothesis(family="fill", rule=by_most_common, detail="most_common")
    yield Hypothesis(family="fill", rule=by_least_common, detail="least_common")


def _family_upscale(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = every cell blown up to a k x k block."""
    for factor in (2, 3):
        def rule(x: Grid, _k: int = factor) -> Grid | None:
            return O.upscale(x, _k)

        yield Hypothesis(family="upscale", rule=rule, detail=f"x{factor}")


def _family_mirror_tile(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the grid tiled into a 2x2 mirror block."""
    def rule(x: Grid) -> Grid | None:
        return O.mirror_tile(x)

    yield Hypothesis(family="mirror_tile", rule=rule, detail="2x2")


def _family_strip_border(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the grid with its outer ring removed."""
    def rule(x: Grid) -> Grid | None:
        return O.strip_border(x, 1)

    yield Hypothesis(family="strip_border", rule=rule, detail="1")


# ---------------------------------------------------------------------------
# learned families
#
# These do not guess a parameter -- they *learn* it from the train pairs and
# keep the rule only if it reproduces every pair. That is the 2025 report's
# "refinement loop" in its cleanest form.
# ---------------------------------------------------------------------------
def _learn_gravity(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = every cell slid as far as it goes in one direction."""
    for direction in ("down", "up", "left", "right"):
        def rule(x: Grid, _d: str = direction) -> Grid | None:
            return O.gravity(x, _d)

        yield Hypothesis(family="gravity", rule=rule, detail=direction)


def _learn_fill_holes(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = enclosed background filled with the enclosing colour."""
    def rule(x: Grid) -> Grid | None:
        return O.fill_holes(x)

    yield Hypothesis(family="fill_holes", rule=rule, detail="enclosing")


def _learn_mask_color(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = only the cells of one colour (or only the other cells)."""
    for keep in (True, False):
        def rule(x: Grid, _keep: bool = keep) -> Grid | None:
            colors = O.color_counts(x)
            if not colors:
                return None
            colour = min(colors.items(), key=lambda kv: (-kv[1], kv[0]))[0]
            return O.mask_color(x, colour, _keep)

        yield Hypothesis(family="mask_color", rule=rule, detail=f"keep={keep}")


def _learn_recolor_by_rank(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the grid with each object recoloured by its rank.

    The rank -> colour mapping is *read off* the train pairs: for each object
    in the input, the output tells us which colour that object became. The
    rule is only kept when the mapping is identical across every train pair.
    """
    orders = {
        "size_desc": lambda g: O.order_by_size(g, True),
        "size_asc": lambda g: O.order_by_size(g, False),
        "reading": lambda g: O.order_by_reading(g, False),
        "reading_rev": lambda g: O.order_by_reading(g, True),
        "color_desc": lambda g: O.order_by_color(g, True),
        "color_asc": lambda g: O.order_by_color(g, False),
    }
    for name, make_key in orders.items():
        learned: dict[int, int] = {}
        consistent = True
        for src, dst in train:
            if len(src) != len(dst) or any(len(a) != len(b) for a, b in zip(src, dst)):
                consistent = False
                break
            objs = O.components(src)
            if not objs:
                consistent = False
                break
            objs = sorted(objs, key=make_key(src))
            # read the new colour of each object off the output
            for rank, obj in enumerate(objs):
                colours = {dst[r][c] for r, c in obj.cells}
                if len(colours) != 1:
                    consistent = False
                    break
                new = next(iter(colours))
                if rank in learned and learned[rank] != new:
                    consistent = False
                    break
                learned[rank] = new
            if not consistent:
                break
        if not consistent or not learned:
            continue

        def rule(x: Grid, _key=make_key, _map: dict = dict(learned)) -> Grid | None:
            return O.recolor_by_order(x, _key(x), _map)

        yield Hypothesis(
            family="recolor_by_rank",
            rule=rule,
            detail=f"{name} {sorted(learned.items())}",
        )


def _learn_pack_crops(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the objects' bounding boxes laid out in a grid, row-major.

    The number of columns is *learned* from the train pairs.
    """
    for cols in range(1, 9):
        def rule(x: Grid, _cols: int = cols) -> Grid | None:
            objs = O.reading_order(O.components(x))
            if not objs:
                return None
            return O.pack_crops_from(x, objs, _cols)

        yield Hypothesis(family="pack_crops", rule=rule, detail=f"cols={cols}")


def _learn_color_object_filter(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the grid with objects of one colour removed, or only kept."""
    for mode in ("remove", "keep"):
        for color in range(10):
            def rule(x: Grid, _m: str = mode, _c: int = color) -> Grid | None:
                if not O.components(x):
                    return None
                if _m == "remove":
                    return O.remove_color_objects(x, _c)
                return O.keep_color_objects(x, _c)

            yield Hypothesis(family="color_object_filter", rule=rule, detail=f"{mode}={color}")


def _learn_dedup_shapes(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the grid with duplicate-shaped objects removed."""
    def rule(x: Grid) -> Grid | None:
        return O.dedup_shapes(x)

    yield Hypothesis(family="dedup_shapes", rule=rule, detail="keep_first")


def _learn_object_to_pixel(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = a 1x1 grid holding one selected object's colour."""
    for name, pick in _selectors():
        def rule(x: Grid, _pick=pick) -> Grid | None:
            obj = _pick(x)
            if obj is None:
                return None
            return [[obj.color]]

        yield Hypothesis(family="object_to_pixel", rule=rule, detail=name)


def _family_extend_lines(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = every painted cell extended in one direction to the edge."""
    for direction in ("down", "up", "right", "left", "ne", "nw", "se", "sw"):
        def rule(x: Grid, _d: str = direction) -> Grid | None:
            return O.extend_lines(x, _d)

        yield Hypothesis(family="extend_lines", rule=rule, detail=direction)


def _family_connect_same_color(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the grid plus straight lines between aligned same-colour cells."""
    def rule(x: Grid) -> Grid | None:
        return O.connect_same_color(x)

    yield Hypothesis(family="connect_same_color", rule=rule, detail="aligned")


def _family_mirror_complete(train: list[Pair]) -> Iterable[Hypothesis]:
    """output = the input completed with (a piece of) its own mirror."""
    for mode in ("beside", "stack", "beside_flipud", "stack_fliplr", "quad"):
        def rule(x: Grid, _m: str = mode) -> Grid | None:
            return O.mirror_complete(x, _m)

        yield Hypothesis(family="mirror_complete", rule=rule, detail=mode)


def _colored(base_family):
    """Yield colour-map composed variants of a shape-preserving family.

    The base family enumerates its candidate rules; composing each with the
    colour maps *consistent with the train pairs* makes the primitive
    colour-aware, which is what the gap profile says most misses need
    (479/971 unsolved tasks change the palette).
    """
    def family(train: list[Pair]) -> Iterable[Hypothesis]:
        cmaps = G.fit_color_map(train)
        for hyp in base_family(train):
            for i, cmap in enumerate(cmaps):
                if i > 4:
                    break
                if not cmap:
                    continue

                def rule(x: Grid, _h=hyp.rule, _c=cmap) -> Grid | None:
                    return G.apply_color_map(_h(x), _c)

                yield Hypothesis(
                    family=f"{hyp.family}+color",
                    rule=rule,
                    detail=f"{hyp.detail} cmap={_compact(cmap)}",
                )

    return family


FAMILIES: tuple[Callable[[list[Pair]], Iterable[Hypothesis]], ...] = (
    _family_identity,
    _family_symmetry_color,
    _family_color_only,
    _family_crop_color,
    _family_topleft_color,
    _family_tiled,
    _family_select_object,
    _family_object_bbox,
    _family_keep_one_object,
    _family_count_to_grid,
    _family_fill,
    _family_upscale,
    _family_mirror_tile,
    _family_strip_border,
    _learn_gravity,
    _learn_fill_holes,
    _learn_mask_color,
    _learn_recolor_by_rank,
    _learn_pack_crops,
    _learn_color_object_filter,
    _learn_dedup_shapes,
    _learn_object_to_pixel,
    _family_extend_lines,
    _family_connect_same_color,
    _family_mirror_complete,
    _colored(_learn_gravity),
    _colored(_family_extend_lines),
    _colored(_family_connect_same_color),
    _colored(_learn_fill_holes),
    _colored(_family_keep_one_object),
    _colored(_learn_mask_color),
)


def _compact(cmap: dict[int, int]) -> str:
    changed = {k: v for k, v in cmap.items() if k != v}
    return "id" if not changed else ",".join(f"{k}->{v}" for k, v in sorted(changed.items()))


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------
def fits_train(h: Hypothesis, train: list[Pair]) -> bool:
    if not train:
        return False
    for src, dst in train:
        try:
            pred = h.rule(src)
        except Exception:  # noqa: BLE001
            return False
        if pred is None or not G.is_grid(pred):
            return False
        if not G.eq(pred, dst):
            return False
    return True


def find_hypotheses(task: Task, limit: int = 12) -> list[Hypothesis]:
    """Every hypothesis consistent with all train pairs."""
    kept: list[Hypothesis] = []
    seen: set[str] = set()
    for family in FAMILIES:
        for h in family(task.train):
            if not fits_train(h, task.train):
                continue
            key = f"{h.family}|{h.detail}"
            if key in seen:
                continue
            seen.add(key)
            kept.append(h)
            if len(kept) >= limit:
                return kept
    return kept


def solve(task: Task, max_attempts: int = 2) -> list[list[Grid]]:
    """Predictions per test input, each with up to ``max_attempts`` guesses.

    The competition gives **two attempts per task** and scores the task if
    either one is exactly right. So the two guesses must not be two samples of
    the same idea -- they should come from **different rule families**, so a
    wrong first guess still has a real second chance.

    Order of preference:
      1. the best hypothesis's prediction;
      2. the first prediction produced by a *different* family;
      3. any further distinct prediction.
    """
    hyps = find_hypotheses(task)
    results: list[list[Grid]] = []
    for test_input in task.test:
        guesses: list[Grid] = []
        used_families: list[str] = []

        def add(h: Hypothesis) -> None:
            for g in h.predict(test_input):
                if not any(G.eq(g, existing) for existing in guesses):
                    guesses.append(g)
                    used_families.append(h.family)
                    return

        # 1) best hypothesis
        for h in hyps:
            add(h)
            if guesses:
                break
        # 2) first hypothesis from a different family
        for h in hyps:
            if h.family in used_families:
                continue
            add(h)
            if len(guesses) >= min(2, max_attempts):
                break
        # 3) anything else that is still distinct
        for h in hyps:
            if len(guesses) >= max_attempts:
                break
            add(h)
        results.append(guesses[:max_attempts])
    return results


# ---------------------------------------------------------------------------
# task parsing
# ---------------------------------------------------------------------------
def parse_task(task_id: str, blob: dict) -> Task | None:
    train: list[Pair] = []
    for pair in blob.get("train") or []:
        src = pair.get("input")
        dst = pair.get("output")
        if not G.is_grid(src) or not G.is_grid(dst):
            return None
        train.append((src, dst))
    test: list[Grid] = []
    test_outputs: list[Grid] = []
    for pair in blob.get("test") or []:
        src = pair.get("input")
        if not G.is_grid(src):
            return None
        test.append(src)
        dst = pair.get("output")
        if G.is_grid(dst):
            test_outputs.append(dst)
    if not train or not test:
        return None
    return Task(task_id=task_id, train=train, test=test, test_outputs=test_outputs)


def parse_task_set(blob: dict) -> list[Task]:
    tasks = []
    for task_id, raw in (blob or {}).items():
        t = parse_task(task_id, raw)
        if t is not None:
            tasks.append(t)
    tasks.sort(key=lambda t: t.task_id)
    return tasks


def build_submission(
    tasks: Sequence[Task],
    predictions: dict[str, list[list[Grid]]],
    attempts: int = 2,
) -> dict:
    """Build the Kaggle ``submission.json`` payload.

    Every task id in the challenge file must appear, and both ``attempt_1``
    and ``attempt_2`` must be present even when they are identical.
    """
    out: dict[str, list[dict]] = {}
    for task in tasks:
        entries = predictions.get(task.task_id, [])
        rows = []
        for i, _test_input in enumerate(task.test):
            guesses = entries[i] if i < len(entries) else []
            a1 = guesses[0] if len(guesses) > 0 else []
            a2 = guesses[1] if len(guesses) > 1 else guesses[0] if guesses else []
            rows.append(
                {
                    "attempt_1": _as_grid(a1),
                    "attempt_2": _as_grid(a2),
                }
            )
        if not rows:
            rows = [{"attempt_1": [], "attempt_2": []}]
        out[task.task_id] = rows
    return out


def _as_grid(g: Sequence[Sequence[int]]) -> list[list[int]]:
    if not g:
        return []
    return [list(row) for row in g]
