# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from pathlib import Path

from glimmer.common import resources

from .pytest_context import get_context


def expected_images_path() -> Path:
    ctx = get_context()
    anchor = resources.resolve_anchor(ctx.module)
    return resources.resources_path("expected-images", anchor=anchor).absolute()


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
