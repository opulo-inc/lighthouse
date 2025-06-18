# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, cast, override

import pytest

import glimmer.simulator
from glimmer.cameraio import ICameraIO
from glimmer.common import resources
from glimmer.dogfood.core.activity import IActivity, IActivityManager
from glimmer.dogfood.models import ILumen
from glimmer.machineio import IMachineIO
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import MachineIOShell
from glimmer.simulator.shells.cameraio_shell import CameraIOShell

from .activity_context import ActivityContext


@dataclass
class LumenShell(ILumen):
    simulator: glimmer.simulator.Simulator
    machineio: IMachineIO
    cameraio: ICameraIO
    pnp: PickAndPlace

    cameraio_shell: CameraIOShell

    @classmethod
    def create(cls, *, machineio: MachineIOShell, cameraio: CameraIOShell) -> LumenShell:
        machineio.simulator.reset()

        settings = create_settings_from_simulator(machineio.simulator)

        pnp = PickAndPlace(
            motion=machineio.motion(),
            cameraio=cameraio,
            settings=settings,
        )

        lumen = LumenShell(
            simulator=machineio.simulator,
            machineio=machineio,
            cameraio=pnp.cameraio,
            cameraio_shell=cameraio,
            pnp=pnp,
        )

        return lumen


@pytest.fixture
def cameraio_shell(virtual_serial_simulator_machineio) -> CameraIOShell:
    return glimmer.simulator.CameraIOShell(simulator_=virtual_serial_simulator_machineio.simulator)


@pytest.fixture
def lumen_shell(virtual_serial_simulator_machineio, cameraio_shell) -> LumenShell:
    return LumenShell.create(machineio=virtual_serial_simulator_machineio, cameraio=cameraio_shell)


@pytest.fixture
def context_factory(lumen_shell: LumenShell):
    manager = ActivityManagerStub()

    def factory(config_path: Path | str) -> ActivityContext:
        if isinstance(config_path, str):
            config_path = resources.path(f"configs/{config_path}")

        context = ActivityContext.create_from_config_path(
            lumen=lumen_shell,
            config_path=config_path,
        )
        context.activity_manager = manager
        return context

    return factory


@dataclass
class ActivityManagerStub(IActivityManager[str]):
    current_activity: str = "unset"

    @override
    def change_activity(self, destination: str) -> None:
        self.current_activity = destination


@pytest.fixture
def activity_factory(lumen_shell: LumenShell, context_factory):
    fixture = ActivityFactoryFixture(
        simulator=lumen_shell.simulator,
        context_factory=context_factory,
    )

    try:
        yield fixture
    finally:
        fixture.cleanup()


class IActivityWithDogfoodContext(IActivity, Protocol):
    def __init__(self, *, context: ActivityContext): ...  # pyright: ignore[reportMissingSuperCall]


@dataclass(kw_only=True)
class ActivityFactoryFixture:
    simulator: glimmer.simulator.Simulator
    context_factory: Callable[[Path | str], ActivityContext]
    context: ActivityContext | None = None

    _activities: list[IActivity] = field(default_factory=list, init=False)

    @property
    def current_activity_name(self) -> str:
        assert self.context is not None
        return cast(ActivityManagerStub, self.context.activity_manager).current_activity

    def cleanup(self):
        for activity in self._activities:
            activity.exit()

    def create_context(self, config_path: Path | str) -> ActivityContext:
        self.context = self.context_factory(config_path)
        return self.context

    def create_activity[ActivityT: IActivityWithDogfoodContext](
        self, activity_type: type[ActivityT], config_path: Path | str | None = None
    ) -> ActivityT:
        if config_path is not None:
            self.context = self.create_context(config_path)

        assert self.context is not None, (
            "either config_path must be specified or context must be created before creating the activity"
        )

        activity = activity_type(context=self.context)
        self._activities.append(activity)

        activity.enter()

        return activity

    __call__ = create_activity
