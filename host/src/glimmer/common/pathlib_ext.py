# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import os
import re
import unicodedata
from collections.abc import Iterable
from pathlib import Path

type PathLikeOrStr = os.PathLike[str] | str


def sanitize_filename(value: str, max_len: int | None = 200) -> str:
    """Turn an arbitrary string into a valid filename.

    - Converts from unicode to ASCII
    - Converts spaces and repeated dashes into single dashes
    - Removes characters that aren't alphanumeric, underscore, dot, or dash
    - Converts to lowercase
    - Strips leading/trailing whitespace, dashes, and underscores
    - Limits length to `max_len`
    - Preserves extension

    Refs:
    - https://github.com/django/django/blob/stable/5.1.x/django/utils/text.py#L452
    """
    # normalize to ASCII
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")

    # remove any characters that aren't word characters, dash, or dot.
    value = re.sub(r"[^\w\s\-\.]", "", value.lower())

    # check for extension and remove it and hold onto it for later
    ext_i = value.rfind(".")
    if ext_i > 0:
        value, ext = value[:ext_i], value[ext_i:]
    else:
        ext = ""

    # remove repeated dashes and strip leading/trailing
    value = re.sub(r"[-\s]+", "-", value).strip("-_")

    # limit overall length, including extension
    if max_len:
        value = value[: max_len - len(ext)]

    # add extension back
    value += ext

    return value


def sanitize_path_name(value: str | Path, max_len: int | None = 200):
    """Like `sanitize_filename`, but works with Path objects, sanitizing *only* Path.name."""
    value = Path(value)
    return value.with_name(sanitize_filename(value.name, max_len=max_len))


def first_existing(paths: Iterable[Path | str]) -> Path | None:
    """Returns the first path that resolves to an existing file/directory, otherwise returns None"""
    for p in (Path(p) for p in paths):
        if p.exists():
            return p
    return None


def safe_join(root: str | Path, child: str | Path):
    """Joins two path components and ensures that the result is a child path of `root`.

    Returns the resolved path
    """

    root = Path(root)

    if not root.is_absolute():
        msg = f"join root must be absolute, got '{root!s}'"
        raise ValueError(msg)

    root = root.resolve()

    joined = (root / child).resolve()

    if joined == root:
        msg_0 = f"Joining '{child}' results in parent"
        raise ValueError(msg_0)

    if not joined.is_relative_to(root):
        msg = f"Joining '{child}' results in traversal"
        raise ValueError(msg)

    return joined
