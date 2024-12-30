# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Provides quick access to test resources that live alongside test files."""

import json
from pathlib import Path
from typing import Any

from glimmer.common.canvas2d import ImageBitmap
from glimmer.common.paths import first_existing

from .pytest_context import get_context


def resolve(path_: str | Path) -> Path:
    """Given a path, tries to find it either in the current module's parent directory or in the `resources`
    subdirectory. Raises `FileNotFoundError` on failure."""
    result = first_existing(
        path(path_),
        resources_path(path_),
    )

    if result is None:
        msg = f"Could not find {path_} in {path()} or {resources_path()}"
        raise FileNotFoundError(msg)

    return result


def path(path_: str | Path | None = None) -> Path:
    module_file = get_context().module.__file__
    assert module_file is not None
    parent = Path(module_file).parent

    if path_ is not None:
        return parent / path_

    return parent


def resources_path(path_: str | Path | None = None) -> Path:
    parent = path("resources")
    return parent if path_ is None else parent / path_


def expected_images_path() -> Path:
    return path("resources/expected-images")


def expected_image_path(name: str | None = None) -> Path:
    """Shortcut for getting an image path for tests.

    Expected images are used alongside `image_diff()` to make sure tests that generate/modify images produce expected
    results. The expected images should be stored in `resources/expected-images` and since most tests only generate and
    compare one image, it makes sense to store that at `resources/expected-images/{module}.{test}.webp`.

    This method generates the full path either automatically from the current test (with no `name` argument) or with
    a given name, in case a test needs to compare multiple images.
    """
    if name is None:
        ctx = get_context()
        calling_fn = ctx.function.__name__
        calling_module = ctx.module.__name__.rsplit(".", 1)[-1]
        name = f"{calling_module}.{calling_fn}.webp"

    elif name.rfind(".") == -1:
        name = f"{name}.webp"

    return expected_images_path() / name


def read_text(path_: str | Path) -> str:
    return resolve(path_).read_text()


def read_bytes(path_: str | Path) -> bytes:
    return resolve(path_).read_bytes()


def write_text(path_: str | Path, data: str) -> int:
    return resolve(path_).write_text(data)


def read_json(path_: str | Path, **kwargs) -> Any:
    with resolve(path_).open("r") as fp:
        return json.load(fp, **kwargs)


def write_json(path_: str | Path, obj: Any, **kwargs):
    kwargs.setdefault("indent", 2)
    with resolve(path_).open("w") as fp:
        return json.dump(obj, fp, **kwargs)


def read_image(path_: str | Path):
    return ImageBitmap.load(resolve(path_))
