# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol


class IStepObserver(Protocol):
    """Used to connect a step-specific model (like `CheckMechanicalHome`) to a multistep model (like `Preflight`),
    making sure that the parent model can update its state when the child completes.

    This decouples the complex step-specific models from preflight, making it easier to independently use and test
    them."""

    def on_skip(self): ...
    def on_complete(self): ...
    def on_cancel(self): ...
