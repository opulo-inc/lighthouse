# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood.common import store

from . import basic_settings, camera_connection, machine_connection
from .machine import Machine
from .model import Outcome, SetupWizard

type CheckService = (
    machine_connection.Service
    | camera_connection.Service
    | mechanical_home.Service
    | visual_home.Service
    | primary_nozzle.Service
    | basic_settings.Service
    | bottom_camera.Service
    | secondary_nozzle.Service
)


type IStore = store.singleton.IStore[SetupWizard]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[SetupWizard]]

    def get(self) -> SetupWizard: ...

    machine_connection: Final[machine_connection.IReadOnlyService]
    camera_connection: Final[camera_connection.IReadOnlyService]
    basic_settings: Final[basic_settings.IReadOnlyService]
    mechanical_home: Final[mechanical_home.IReadOnlyService]
    visual_home: Final[visual_home.IReadOnlyService]
    primary_nozzle: Final[primary_nozzle.IReadOnlyService]
    bottom_camera: Final[bottom_camera.IReadOnlyService]
    secondary_nozzle: Final[secondary_nozzle.IReadOnlyService]
    # review: Final[review.IReadOnlyService]


@dataclass(kw_only=True)
class Service:
    settings: Final[settingspkg.Service]
    machine: Final[Machine]
    images: Final[managed_images.IWriter]
    store: Final[IStore] = field(repr=False, default_factory=store.singleton.MemoryStore[SetupWizard])

    on_changed: Final[Emitter[SetupWizard]] = field(default_factory=Emitter)
    on_done: Final[Emitter[SetupWizard, Outcome]] = field(default_factory=Emitter)

    machine_connection: machine_connection.Service = field(init=False)
    camera_connection: camera_connection.Service = field(init=False)
    basic_settings: basic_settings.Service = field(init=False)
    mechanical_home: mechanical_home.Service = field(init=False)
    visual_home: visual_home.Service = field(init=False)
    primary_nozzle: primary_nozzle.Service = field(init=False)
    bottom_camera: bottom_camera.Service = field(init=False)
    secondary_nozzle: secondary_nozzle.Service = field(init=False)
    # review: review.Service = field(init=False)

    def __post_init__(self):
        def _handle_step_done(check: Any):
            self.advance()

        self.machine_connection = machine_connection.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda setup_wizard: setup_wizard.machine_connection,
                to_parent=lambda setup_wizard, check: setattr(setup_wizard, "machine_connection", check),
            ),
            machine=self.machine.machine_connection,
            settings=self.settings,
        )
        self.machine_connection.on_done(_handle_step_done)

        self.camera_connection = camera_connection.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda setup_wizard: setup_wizard.camera_connection,
                to_parent=lambda setup_wizard, check: setattr(setup_wizard, "camera_connection", check),
            ),
            machine=self.machine.camera_connection,
            settings=self.settings,
        )
        self.camera_connection.on_done(_handle_step_done)

        self.basic_settings = basic_settings.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda setup_wizard: setup_wizard.basic_settings,
                to_parent=lambda setup_wizard, check: setattr(setup_wizard, "basic_settings", check),
            ),
            settings=self.settings,
        )
        self.basic_settings.on_done(_handle_step_done)

        self.mechanical_home = mechanical_home.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda setup_wizard: setup_wizard.mechanical_home,
                to_parent=lambda setup_wizard, check: setattr(setup_wizard, "mechanical_home", check),
            ),
            machine=self.machine.mechanical_home,
        )
        self.mechanical_home.on_done(_handle_step_done)

        self.visual_home = visual_home.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda setup_wizard: setup_wizard.visual_home,
                to_parent=lambda setup_wizard, check: setattr(setup_wizard, "visual_home", check),
            ),
            machine=self.machine.visual_home,
            settings=self.settings,
            images=self.images,
        )
        self.visual_home.on_done(_handle_step_done)

        self.primary_nozzle = primary_nozzle.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda setup_wizard: setup_wizard.primary_nozzle,
                to_parent=lambda setup_wizard, check: setattr(setup_wizard, "primary_nozzle", check),
            ),
            machine=self.machine.primary_nozzle,
            settings=self.settings,
        )
        self.primary_nozzle.on_done(_handle_step_done)

        self.bottom_camera = bottom_camera.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda setup_wizard: setup_wizard.bottom_camera,
                to_parent=lambda setup_wizard, check: setattr(setup_wizard, "bottom_camera", check),
            ),
            machine=self.machine.bottom_camera,
            settings=self.settings,
            images=self.images,
        )
        self.bottom_camera.on_done(_handle_step_done)

        self.secondary_nozzle = secondary_nozzle.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda setup_wizard: setup_wizard.secondary_nozzle,
                to_parent=lambda setup_wizard, check: setattr(setup_wizard, "secondary_nozzle", check),
            ),
            machine=self.machine.secondary_nozzle,
            settings=self.settings,
            images=self.images,
        )
        self.secondary_nozzle.on_done(_handle_step_done)

        # self.review = review.Service(
        #     store=store.singleton.ChildStore(
        #         parent=self.store,
        #         to_child=lambda setup_wizard: setup_wizard.review,
        #         to_parent=lambda setup_wizard, check: setattr(setup_wizard, "review", check),
        #     ),
        #     machine=self.machine.review,
        #     settings=self.settings,
        # )
        # self.review.on_done(_handle_step_done)

    def get(self) -> SetupWizard:
        return self.store.get()

    def current_step(self) -> CheckService | None:
        try:
            setup_wizard = self.get()
        except store.DoesNotExistError:
            return None

        step = setup_wizard.current_step

        if step is None:
            return None

        match step:
            case machine_connection.Check():
                return self.machine_connection

            case camera_connection.Check():
                return self.camera_connection

            case basic_settings.Check():
                return self.basic_settings

            case mechanical_home.Check():
                return self.mechanical_home

            case visual_home.Check():
                return self.visual_home

            case primary_nozzle.Check():
                return self.primary_nozzle

            case bottom_camera.Check():
                return self.bottom_camera

            case secondary_nozzle.Check():
                return self.secondary_nozzle

    @contextmanager
    def _mut(self):
        wizard = self.get()
        yield wizard
        self.store.save(wizard)
        self.on_changed.emit(wizard)

    def setup(self):
        wizard = SetupWizard()
        self.store.save(wizard)
        self.on_changed.emit(wizard)

    def start(self) -> CheckService:
        with self._mut() as wizard:
            # TODO: This logic should probably live in the model.
            current_step = wizard.current_step

            if not isinstance(current_step, machine_connection.Check):
                raise InvalidStateError()

            current_step.state.assert_in(machine_connection.State.INITIAL)

            service = self.advance()

            if service is None:
                raise InvalidStateError()

        return service

    def advance(self) -> CheckService | None:
        with self._mut() as wizard:
            if wizard.try_complete():
                self.on_done.emit(wizard, wizard.outcome)
                return None

            current_step = self.current_step()

            if current_step is None:
                return None

            current_step.start()

            return current_step

    def cancel(self):
        with self._mut() as wizard:
            wizard.cancel()
        self.on_done.emit(wizard, wizard.outcome)
