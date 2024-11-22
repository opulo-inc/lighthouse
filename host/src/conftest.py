# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# import logging so that configure() gets called.
import glimmer.common.logging  # noqa: F401 # pyright: ignore[reportUnusedImport]

pytest_plugins = [
    "glimmer.simulator.fixtures",
    "glimmer.common.testing.pytest_context",
]
