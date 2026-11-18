# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.cameraio.cameraio import ICameraIO
from glimmer.common import logging
from glimmer.common import protocol_stub as pstub
from glimmer.common.result import Err, Ok, Result
from glimmer.machineio import GCodeIOError, IMachineIO, LumenMachineIO
from glimmer.pnp import PickAndPlace

from .model import ApplyActions, FullSettings

log = logging.named("settings.applier")


class IApplier(Protocol):
    """Invoked to apply settings changes to various services.

    This decouples settings.Service from the actual complicated service classes, and makes it easier to write tests
    that use settings without needing to construct the world.
    """

    def __call__(self, settings: FullSettings, actions: ApplyActions) -> Result[None, ExceptionGroup]: ...


def create_applier_stub() -> IApplier:
    stub = pstub.create(IApplier)
    pstub.method(stub).return_value = Ok(None)
    return stub


@dataclass(kw_only=True, slots=True, frozen=True)
class Applier(IApplier):
    cameraio: ICameraIO
    machineio: IMachineIO
    pnp: PickAndPlace

    @override
    def __call__(self, settings: FullSettings, actions: ApplyActions):
        errs = []

        log.info("applying settings...", actions=actions)

        if actions.restart_machineio:
            self._apply_machineio_settings(settings)

            try:
                self.machineio.connect(port=settings.machineio.port)
                # NOTE: Reconnecting will cause motion.reset() to be called, so we don't need to do that here.
            except GCodeIOError as err:
                errs.append(err)

        elif actions.update_machineio:
            self._apply_machineio_settings(settings)

            try:
                self.machineio.motion().reset()
            except GCodeIOError as err:
                errs.append(err)

        if actions.update_cameraio:
            self.cameraio.apply_settings(settings.cameraio)

        if actions.update_pnp:
            self.pnp.settings = settings.pnp
            self.pnp.clear_homed()
            self.pnp.clear_xy_calibrated()

        if errs:
            return Err(ExceptionGroup("Errors occurred while applying settings", errs))
        return Ok(None)

    def _apply_machineio_settings(self, settings: FullSettings):
        if isinstance(self.machineio, LumenMachineIO):
            self.machineio.settings = settings.machineio
            self.machineio.motion().settings = settings.machineio.motion
