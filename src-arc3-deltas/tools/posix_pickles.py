#!/usr/bin/env python
"""Make a TAAF bundle's pickles portable from Windows to Linux.

``deploy_target.pkl`` and ``benchmark_initial.pkl`` are produced by
``taaf.deploy.snapshot``/``atomic_pickle_dump`` **on the machine that builds
the bundle**. On Windows that bakes ``pathlib.WindowsPath`` objects into the
pickle, and unpickling them on the Kaggle Linux image dies with::

    UnsupportedOperation: cannot instantiate 'WindowsPath' on your system

(The upstream bundle was built on macOS, so it ships ``PurePosixPath`` and
unpickles fine -- which is why nobody upstream hits this.)

This module rewrites the path objects inside both pickles to POSIX form so the
notebook can load them on Linux. It is a no-op on a bundle that is already
POSIX-clean.

    python src/arc3/tools/posix_pickles.py <bundle-dir>
"""

from __future__ import annotations

import pathlib
import pickle
import sys


class _WindowsPathAsPosix(pathlib.PurePosixPath):
    """Stands in for ``WindowsPath`` while loading a Windows-made pickle."""

    def __new__(cls, *args, **kwargs):  # noqa: D102
        return pathlib.PurePosixPath(*args, **kwargs)


class _Loader(pickle.Unpickler):
    def find_class(self, module: str, name: str):
        if module == "pathlib" and name in ("WindowsPath", "PosixPath"):
            return _WindowsPathAsPosix
        return super().find_class(module, name)


def _to_posix(value: pathlib.PurePath) -> pathlib.PurePosixPath:
    """``C:\\a\\b`` -> ``/a/b`` (best effort; only used for display paths)."""
    text = str(value)
    if len(text) > 2 and text[1] == ":" and text[2] in "\\/":
        text = text[2:].replace("\\", "/")
        if not text.startswith("/"):
            text = "/" + text
    return pathlib.PurePosixPath(text)


def _rewrite(obj, seen: set[int] | None = None):
    """Recursively replace path objects with POSIX ones."""
    if seen is None:
        seen = set()
    if id(obj) in seen:
        return obj
    seen.add(id(obj))
    if isinstance(obj, pathlib.PurePath):
        return _to_posix(obj)
    if isinstance(obj, dict):
        for key in list(obj):
            value = obj[key]
            new_key = _rewrite(key, seen) if isinstance(key, pathlib.PurePath) else key
            new_value = _rewrite(value, seen)
            if new_key is not key:
                del obj[key]
            obj[new_key] = new_value
        return obj
    if isinstance(obj, list):
        for i, value in enumerate(obj):
            obj[i] = _rewrite(value, seen)
        return obj
    if isinstance(obj, tuple):
        return tuple(_rewrite(v, seen) for v in obj)
    if isinstance(obj, set):
        return {_rewrite(v, seen) for v in obj}
    if hasattr(obj, "__dict__") and not isinstance(obj, type):
        for key, value in list(vars(obj).items()):
            new_value = _rewrite(value, seen)
            if new_value is value:
                continue
            try:
                setattr(obj, key, new_value)
            except Exception:
                # frozen dataclasses (e.g. ArcadeSpec) still have __dict__
                object.__setattr__(obj, key, new_value)
    return obj


def sanitize(path: pathlib.Path) -> bool:
    """Rewrite one pickle in place. Returns True when it was changed.

    Always re-dumps: the "did it change" test cannot be a ``repr()``
    comparison, because ``repr()`` of a plain object does not include its
    attributes (the paths live in ``__dict__``).
    """
    with path.open("rb") as fh:
        obj = _Loader(fh).load()
    before = pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL)
    _rewrite(obj)
    after = pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL)
    if before == after:
        return False
    with path.open("wb") as fh:
        fh.write(after)
    return True


def main() -> int:
    bundle = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(".")
    changed = []
    for name in ("deploy_target.pkl", "benchmark_initial.pkl"):
        p = bundle / name
        if not p.is_file():
            print(f"  (skip {name}: not present)")
            continue
        if sanitize(p):
            changed.append(name)
            print(f"  rewrote {name} -> POSIX paths")
        else:
            print(f"  {name} already POSIX-clean")
    print(f"changed: {changed or 'nothing'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
