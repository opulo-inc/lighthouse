# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.events import Emitter


@dataclass(kw_only=True, frozen=True, slots=True)
class Events:
    calibration_changed: Emitter = field(default_factory=Emitter)
    job_changed: Emitter = field(default_factory=Emitter)
    preflight_changed: Emitter = field(default_factory=Emitter)
    preflight_done: Emitter = field(default_factory=Emitter)
    flight_changed: Emitter = field(default_factory=Emitter)
    autopilot_state_changed: Emitter = field(default_factory=Emitter)
    autopilot_advanced: Emitter = field(default_factory=Emitter)
