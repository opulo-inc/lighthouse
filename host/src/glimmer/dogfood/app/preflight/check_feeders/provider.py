# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from glimmer.dogfood.app.preflight.check_feeder.provider import IProvider as ICheckFeederProvider


class IProvider(ICheckFeederProvider, Protocol):
    def initialize_feeders(self) -> Sequence[str]: ...
