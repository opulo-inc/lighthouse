# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Provides quick access to test resources that live alongside test files."""

import json
from pathlib import Path
from typing import Any

from glimmer.common.canvas2d.skia import SkiaImageBitmap

from .pytest_context import get_context


def path(path: str | Path | None = None) -> Path:
    module_file = get_context().module.__file__
    assert module_file is not None
    parent = Path(module_file).parent

    if path is not None:
        return parent / path

    return parent


def read_text(path_: str | Path) -> str:
    return path(path_).read_text()


def read_bytes(path_: str | Path) -> bytes:
    return path(path_).read_bytes()


def write_text(path_: str | Path, data: str) -> int:
    return path(path_).write_text(data)


def read_json(path_: str | Path, **kwargs) -> Any:
    with path(path_).open("r") as fp:
        return json.load(fp, **kwargs)


def write_json(path_: str | Path, obj: Any, **kwargs):
    kwargs.setdefault("indent", 2)
    with path(path_).open("w") as fp:
        return json.dump(obj, fp, **kwargs)


def read_image(path_: str | Path):
    return SkiaImageBitmap.load(path(path_))
