# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# import logging so that configure() gets called.
import pytest

import glimmer.common.logging
from glimmer.common.pathlib_ext import sanitize_filename

_ = glimmer.common.logging  # placate the linters

pytest_plugins = [
    "glimmer.simulator.fixtures",
    "glimmer.common.testing.pytest_plugins",
]


def pytest_addoption(parser):
    parser.addoption(
        "--save-debug-images",
        action="store_true",
        default=False,
        help="save debug images generated during pick and place vision tests.",
    )


@pytest.fixture(scope="session")
def save_debug_images(request) -> bool:
    return request.config.option.save_debug_images


@pytest.fixture
def save_debug_image_name(save_debug_images, request) -> str | None:
    if not save_debug_images:
        return None

    return sanitize_filename(f"{request.function.__name__}.png")
