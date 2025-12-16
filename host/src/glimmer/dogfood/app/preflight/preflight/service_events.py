# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common.events import Emitter

from .step_models import CheckBoard, CheckFeeder


class IPreflightServiceEvents(Protocol):
    on_check_feeder_complete: Emitter[CheckFeeder]
    on_check_board_complete: Emitter[CheckBoard]
