# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Common bits used by all check submodules."""

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.dogfood.common.wizard import StepOutcome


@dataclass(kw_only=True)
class BaseCheck:
    outcome: StepOutcome = field(init=False, default=StepOutcome.NOT_DONE)

    @property
    def is_done(self) -> bool:
        return self.outcome != StepOutcome.NOT_DONE
