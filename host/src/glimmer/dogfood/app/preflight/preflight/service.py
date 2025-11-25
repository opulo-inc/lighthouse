# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.change_notifier import ChangeNotifier

from .model import Preflight
from .step_services import IStepServiceFactory


@dataclass(kw_only=True, slots=True)
class PreflightService(ChangeNotifier):
    step_service_factory: IStepServiceFactory
    preflight: Preflight

    def current_step_service(self) -> object | None:
        step = self.preflight.current_step

        if step is None:
            return None

        return self.step_service_factory(step=step)
