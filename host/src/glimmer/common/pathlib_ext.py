# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import os
import re
import unicodedata
from collections.abc import Iterable
from copy import replace
from dataclasses import dataclass, field
from pathlib import Path
from typing import override

from ulid import ULID

type PathLikeOrStr = os.PathLike[str] | str


@dataclass(frozen=True)
class UniquePath(os.PathLike[str]):
    """A simple wrapper over a `Path` that adds a unique identifier to the front."""

    naked_path: Path
    ulid: ULID = field(default_factory=ULID)

    # How much of the ULID to use when creating the path. For saving files it's rarely needed to use all 26 characters,
    # as the 10 character timestamp is generally more than enough. We use 12 by default just to be safe.
    ulid_length: int = 12

    @classmethod
    def create(cls, path: PathLikeOrStr | UniquePath, *, ulid: ULID | None = None):
        if isinstance(path, cls):
            return path
        return cls(naked_path=Path(path), ulid=ulid if ulid is not None else ULID())

    @property
    def path(self) -> Path:
        naked = self.naked_path
        ulid_part = str(self.ulid)[: self.ulid_length]
        return naked.with_stem(f"{ulid_part}-{naked.stem}")

    @property
    def stem(self) -> str:
        return self.naked_path.stem

    def with_stem(self, stem):
        return replace(self, naked_path=self.naked_path.with_stem(stem))

    @override
    def __fspath__(self) -> str:
        return str(self)

    @override
    def __str__(self) -> str:
        return str(self.path)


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
