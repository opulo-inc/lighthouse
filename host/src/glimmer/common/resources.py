# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Provides quick access to resources alongside source & test files.

This is similar to `importlib.resources` but with some useful differences:

- It can locate resources relative to the git project root.
- It can locate a resource within one of several possible directories.
- It only supports loading resources from the filesystem, it doesn't work with `zipimport` or other exotic loaders.

Refs:
- https://docs.python.org/3/library/importlib.resources.html
- https://importlib-resources.readthedocs.io/en/latest/using.html#extending
"""

from __future__ import annotations

import contextlib
import functools
import importlib
import itertools
import json
import sys
import tomllib
import types
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from glimmer import __about__
from glimmer.common.canvas2d import ImageBitmap
from glimmer.common.pathlib_ext import first_existing

type Anchor = str | types.ModuleType | Path


def path(name: str, *, anchor: Anchor | None = None, include_ancestors: bool = True) -> Path:
    """Given a filename, tries to find it among the various resource directories. Raises a FileNotFoundError if the
    path isn't found in any resource directory."""
    resource_paths = all_paths(anchor=anchor, include_ancestors=include_ancestors)

    result = first_existing(_maybe_join(p, name) for p in resource_paths)

    if result is None:
        msg = f"Could not find {name} in any of {', '.join(str(p) for p in resource_paths)}"
        raise FileNotFoundError(msg)

    return result


def package_root() -> Path:
    return Path(__about__.__spec__.origin).parent


def package_path(child: str | None = None, *, anchor: Anchor | None = None) -> Path:
    """Returns a path relative to the the package's directory."""
    root = resolve_anchor(anchor)
    return _maybe_join(root, child)


def resources_path(child: str | None = None, anchor: Anchor | None = None) -> Path:
    """Returns the path relative to the package's `resources/` directory."""
    return _maybe_join(package_path("resources", anchor=anchor), child)


def datasets_path(child: str | None = None):
    """Returns the path to Glimmer's datasets.

    Datasets are currently stored in the project's top-level `dataset` directory, though that may change in the future- if
    managing the dataset within the same repo with git-lfs proves to be too painful, we may split it into its own repository
    or move it to Digitalocean storage.

    NOTE: This should only be called in tests, where we can be certain that the git root is available.
    """
    return _maybe_join(_find_git_root() / "datasets", child)


def ancestor_paths(anchor: Anchor | None = None) -> list[Path]:
    """Returns a list of paths to anchor's directory and its parent directories, up to the package root."""
    root = package_root()
    anchor = resolve_anchor(anchor)
    paths = [anchor]

    cwd = anchor
    for p in itertools.chain((cwd,), cwd.parents):
        paths.append(p)
        if p == root:
            break

    return paths


def all_paths(*, anchor: Anchor | None = None, include_ancestors: bool = True) -> list[Path]:
    anchor = resolve_anchor(anchor)

    paths = [anchor]

    if include_ancestors:
        paths.extend(ancestor_paths(anchor=anchor))

    for path in list(paths):
        paths.append(resources_path(anchor=path))

    with contextlib.suppress(FileNotFoundError):
        paths.append(datasets_path())

    return paths


def git_root() -> Path:
    return _find_git_root()


def relative_to_git_root(path: Path):
    return path.absolute().relative_to(git_root())


def read_text(name: str | Path, *, anchor: Anchor | None = None) -> str:
    return _path_if_needed(name, anchor).read_text()


def read_bytes(name: str | Path, *, anchor: Anchor | None = None) -> bytes:
    return _path_if_needed(name, anchor).read_bytes()


def read_json(name: str | Path, *, anchor: Anchor | None = None, **kwargs) -> Any:
    with _path_if_needed(name, anchor).open("r") as fp:
        return json.load(fp, **kwargs)


def read_toml(name: str | Path, *, anchor: Anchor | None = None, **kwargs) -> dict[str, Any]:
    with _path_if_needed(name, anchor).open("rb") as fp:
        return tomllib.load(fp, **kwargs)


def read_image(name: str | Path, *, anchor: Anchor | None = None):
    return ImageBitmap.load(_path_if_needed(name, anchor))


def _path_if_needed(name: str | Path, anchor: Anchor | None = None) -> Path:
    if isinstance(name, str):
        return path(name, anchor=anchor)
    return name


def _maybe_join(path: Path, child: str | None):
    if child is not None:
        child = child.lstrip("/")
        return path / child
    return path


def resolve_anchor(anchor: Anchor | None = None, *, ignore_files: Sequence[str] | None = None) -> Path:
    match anchor:
        case Path():
            return anchor
        case str():
            return resolve_anchor(importlib.import_module(anchor))
        case None:
            return resolve_anchor(_infer_caller(ignore_files=ignore_files))
        case types.ModuleType():
            spec = anchor.__spec__

            if spec is None or spec.has_location is False or spec.origin is None:
                msg = f"can't load resources from {anchor}, it has no source file"
                raise RuntimeError(msg)

            return Path(spec.origin).parent


def _infer_caller(*, ignore_files: Sequence[str] | None = None, depth=2) -> str:
    """Walks the stack and find the frame of the first caller not in this module, adapted from importlib.resources"""
    ignore_files_set = set(ignore_files) if ignore_files is not None else set()
    ignore_files_set.add(__file__)

    # NOTE: Using `sys._getframe()` is significantly faster than using `inspect.stack()` as inspect gets the source
    # file data for *every* frame in the stack. Despite the `_`, `_getframe()` is documented and safe to use.
    frame = sys._getframe(depth)  # pyright: ignore[reportPrivateUsage]
    while frame:
        if frame.f_code.co_filename not in ignore_files_set and "__name__" in frame.f_globals:
            return frame.f_globals["__name__"]
        frame = frame.f_back

    raise RuntimeError()


@functools.cache
def _find_git_root() -> Path:
    cwd = Path().absolute()
    for p in itertools.chain((cwd,), cwd.parents):
        if (p / ".git").exists():
            return p

    msg = "Could not locate git root"
    raise FileNotFoundError(msg)
