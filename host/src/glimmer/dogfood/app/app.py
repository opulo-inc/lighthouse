# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import InitVar, dataclass, field
from typing import Final, Literal

from glimmer import simulator
from glimmer.cameraio import CameraIO, CameraIOSettings, ICameraIO, cameraio
from glimmer.common import lifespan, logging
from glimmer.common.app_paths import AppPaths
from glimmer.common.events import Emitter
from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.dogfood.common import wizard as wizardpkg
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen import find_lumen_serial_port
from glimmer.machineio.lumen_machineio import LumenMachineIO, LumenMachineIOSettings
from glimmer.pnp import PickAndPlace

from . import (
    check_machine_adapters,
    feeders,
    flight,
    flight_machine_adapter,
    flight_report,
    job,
    managed_images,
    preflight,
    preflight_machine_adapters,
    projects,
    session,
    settings,
    setup_wizard,
    setup_wizard_machine_adapters,
    wizards,
)
from .flows import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    setup_photon_feeder,
    setup_strip_feeder,
    visual_home,
)
from .model import AppState, Mode
from .preflight import boards as preflight_boards
from .preflight import feeders as preflight_feeders
from .preflight import review as preflight_review
from .setup_wizard import basic_settings, camera_connection, machine_connection


class WizardName(StateEnum):
    SETUP = enum.auto()
    SETUP_PHOTON_FEEDER = enum.auto()
    SETUP_STRIP_FEEDER = enum.auto()
    PREFLIGHT = enum.auto()


@dataclass(kw_only=True, repr=False, slots=True, frozen=True)
class Flows:
    machine_connection: Final[machine_connection.Service]
    camera_connection: Final[camera_connection.Service]
    basic_settings: Final[basic_settings.Service]
    mechanical_home: Final[mechanical_home.Service]
    visual_home: Final[visual_home.Service]
    bottom_camera: Final[bottom_camera.Service]
    primary_nozzle: Final[primary_nozzle.Service]
    secondary_nozzle: Final[secondary_nozzle.Service]
    setup_photon_feeder: Final[setup_photon_feeder.Service]
    setup_strip_feeder: Final[setup_strip_feeder.Service]
    preflight_boards: Final[preflight_boards.Service]
    preflight_feeders: Final[preflight_feeders.Service]
    preflight_review: Final[preflight_review.Service]


@dataclass(kw_only=True, repr=False, slots=True, frozen=True)
class Services:
    settings: Final[settings.Service]
    images: Final[managed_images.Store]
    projects: Final[projects.Service]
    job: Final[job.Service]
    feeders: Final[feeders.Service]
    session: Final[session.Service]
    flight: Final[flight.Service]
    autopilot: Final[flight.Autopilot]
    flight_report: Final[flight_report.Service]

    flows: Final[Flows]
    preflight: Final[preflight.PreflightWizardService]
    setup_wizard: Final[setup_wizard.SetupWizardService]
    setup_photon_feeder_wizard: Final[wizardpkg.Service]
    setup_strip_feeder_wizard: Final[wizardpkg.Service]
    wizards: Final[wizards.Service]


log = logging.named("app")


@dataclass(kw_only=True, repr=False, slots=True)
class App:
    app_paths: Final[AppPaths] = field(
        default_factory=lambda: AppPaths.create_default(
            "glimmer",
            "beta",
        )
    )
    machineio_creator: InitVar[Callable[[LumenMachineIOSettings], IMachineIO]] = field(
        default=lambda s: LumenMachineIO(settings=s)
    )
    cameraio_creator: InitVar[Callable[[CameraIOSettings], ICameraIO]] = field(default=lambda s: CameraIO(settings=s))

    machineio: IMachineIO = field(init=False)
    cameraio: ICameraIO = field(init=False)
    pnp: PickAndPlace = field(init=False)

    on_state_changed: Final[Emitter[AppState]] = field(init=False, repr=False, default_factory=Emitter)

    services: Services = field(init=False, repr=False)

    _state: AppState = field(init=False, repr=False, default_factory=AppState)
    _op_lock: Final[threading.RLock] = field(init=False, default_factory=threading.RLock, repr=False)
    _simulator_instance: simulator.RunningInstance | None = field(
        init=False, default_factory=simulator.get_running_instance, repr=False
    )

    def __post_init__(
        self,
        machineio_creator: Callable[[LumenMachineIOSettings], IMachineIO],
        cameraio_creator,
    ):
        log.debug(
            "initializing app",
            config_path=self.app_paths.config,
            state_path=self.app_paths.state,
        )
        log.info("creating app services...")

        with self._op_lock:
            log.info("loading settings...")
            settings_ = settings.Service(
                path=self.app_paths.config / "settings.toml",
            )
            loaded_settings = settings_.get_full()

            log.info("creating low-level services: machineio, cameraio, and pnp...")
            self.machineio = machineio_creator(loaded_settings.machineio)
            self.cameraio = cameraio_creator(loaded_settings.cameraio)
            self.pnp = PickAndPlace(
                motion=self.machineio.motion(),
                cameraio=self.cameraio,
                settings=loaded_settings.pnp,
            )
            settings_.applier = settings.Applier(
                cameraio=self.cameraio,
                machineio=self.machineio,
                pnp=self.pnp,
            )

            log.info("creating high-level services...")
            images = managed_images.Store(
                root_path=self.app_paths.state / "images",
            )

            projects_ = projects.Service.create_with_file_storage(self.app_paths.config)

            job_ = job.Service.create_with_initial_job(
                job=job.Job(),
            )

            feeders_ = feeders.Service.create(
                job=job_,
                photonio=self.machineio.photonio(),
            )

            session_ = session.Service(
                projects=projects_,
                job=job_,
                feeders=feeders_,
            )

            wizards_ = wizards.Service()

            sw_machine = setup_wizard_machine_adapters.create_machine(
                machineio=self.machineio,
                pnp=self.pnp,
            )
            pf_machine = preflight_machine_adapters.create_machine(
                pnp=self.pnp,
            )

            setup_photon_feeder_ = setup_photon_feeder.Service(
                machine=check_machine_adapters.SetupPhotonFeederMachine(
                    pnp=self.pnp,
                ),
                photon=feeders_.photon,
            )

            setup_strip_feeder_ = setup_strip_feeder.Service(
                machine=check_machine_adapters.SetupStripFeederMachine(
                    pnp=self.pnp,
                ),
                strip=feeders_.strip,
                settings=settings_,
            )

            flows_ = Flows(
                machine_connection=machine_connection.Service(
                    machine=sw_machine.machine_connection,
                    settings=settings_,
                ),
                camera_connection=camera_connection.Service(
                    machine=sw_machine.camera_connection,
                    settings=settings_,
                ),
                basic_settings=basic_settings.Service(
                    settings=settings_,
                ),
                mechanical_home=mechanical_home.Service(
                    machine=sw_machine.mechanical_home,
                ),
                visual_home=visual_home.Service(
                    machine=sw_machine.visual_home,
                    settings=settings_,
                    images=images,
                ),
                primary_nozzle=primary_nozzle.Service(
                    machine=sw_machine.primary_nozzle,
                    settings=settings_,
                ),
                secondary_nozzle=secondary_nozzle.Service(
                    machine=sw_machine.secondary_nozzle,
                    settings=settings_,
                    images=images,
                ),
                bottom_camera=bottom_camera.Service(
                    machine=sw_machine.bottom_camera,
                    settings=settings_,
                    images=images,
                ),
                setup_photon_feeder=setup_photon_feeder_,
                setup_strip_feeder=setup_strip_feeder_,
                preflight_boards=preflight_boards.Service(
                    machine=pf_machine.boards,
                    job=job_,
                    images=images,
                ),
                preflight_feeders=preflight_feeders.Service(
                    feeders=feeders_,
                    setup_photon_feeder=setup_photon_feeder_,
                    setup_strip_feeder=setup_strip_feeder_,
                ),
                preflight_review=preflight_review.Service(
                    machine=pf_machine.review,
                    job=job_,
                    feeders=feeders_,
                    settings=settings_,
                ),
            )

            setup_wizard_ = setup_wizard.create(
                flows=setup_wizard.Flows(
                    machine_connection=flows_.machine_connection,
                    camera_connection=flows_.camera_connection,
                    basic_settings=flows_.basic_settings,
                    mechanical_home=flows_.mechanical_home,
                    visual_home=flows_.visual_home,
                    primary_nozzle=flows_.primary_nozzle,
                    bottom_camera=flows_.bottom_camera,
                    secondary_nozzle=flows_.secondary_nozzle,
                ),
            )

            setup_photon_feeder_wizard = wizardpkg.Service(
                WizardName.SETUP_PHOTON_FEEDER,
                step_services={
                    "mechanical_home": flows_.mechanical_home,
                    "visual_home": flows_.visual_home,
                    "setup_photon_feeder": flows_.setup_photon_feeder,
                },
            )

            setup_strip_feeder_wizard = wizardpkg.Service(
                WizardName.SETUP_STRIP_FEEDER,
                step_services={
                    "mechanical_home": flows_.mechanical_home,
                    "visual_home": flows_.visual_home,
                    "setup_strip_feeder": flows_.setup_strip_feeder,
                },
            )

            preflight_ = preflight.create(
                flows=preflight.Flows(
                    mechanical_home=flows_.mechanical_home,
                    visual_home=flows_.visual_home,
                    feeders=flows_.preflight_feeders,
                    boards=flows_.preflight_boards,
                    review=flows_.preflight_review,
                ),
            )

            flight_ = flight.Service(
                feeders=feeders_,
                machine=flight_machine_adapter.Machine(pnp=self.pnp),
                job=job_,
                images=images,
            )

            autopilot_ = flight.Autopilot(
                flight=flight_,
            )

            flight_report_ = flight_report.Service(
                root=self.app_paths.state / "flight_reports",
                settings=settings_,
                job=job_,
                images=images,
                flight=flight_,
                feeders=feeders_,
            )

            self.services = Services(
                settings=settings_,
                images=images,
                job=job_,
                projects=projects_,
                feeders=feeders_,
                session=session_,
                flight=flight_,
                autopilot=autopilot_,
                flight_report=flight_report_,
                setup_wizard=setup_wizard_,
                preflight=preflight_,
                wizards=wizards_,
                flows=flows_,
                setup_photon_feeder_wizard=setup_photon_feeder_wizard,
                setup_strip_feeder_wizard=setup_strip_feeder_wizard,
            )

        log.success("created all services, ready to start")

    @contextmanager
    def context(self) -> Generator[Services]:
        with self._op_lock:
            yield self.services

    def get_state(self) -> AppState:
        return self._state

    def _set_state(self, state: AppState):
        self._state = state
        self.on_state_changed.emit(state)

    def lifespan(self):
        log.info("starting...")

        with lifespan.Stack() as stack:
            stack.enter(lifespan.StartupShutdown(self.machineio))
            stack.enter(lifespan.StartupShutdown(self.cameraio))
            stack.enter(self.services.images)
            stack.enter(self.services.autopilot)
            stack.enter(self.services.flight_report)
            stack.enter(self._job_persistence)

            self._setup_low_level_services()
            self._setup_events()
            self._set_initial_mode()

            log.success("startup complete")

            yield

            log.info("shutting down...")

        log.success("shutdown complete")

    def _change_mode(self, new_mode: Mode):
        log.info(f"changing mode to {new_mode}...")
        appstate = self.get_state()
        appstate.mode = new_mode
        self._set_state(appstate)

    def _setup_events(self):

        def handle_preflight_wizard_done(preflight_: preflight.PreflightWizard):
            match preflight_.outcome:
                case wizardpkg.Outcome.COMPLETED:
                    log.info("preflight completed, starting flight...")
                    self._start_flight()
                case wizardpkg.Outcome.CANCELLED:
                    log.info("preflight cancelled, returning to edit job...")
                    self._change_mode(Mode.EDIT_JOB)
                case wizardpkg.Outcome.NOT_DONE:
                    log.warning("preflight unexpectedly wasn't done?")
                    return

        def handle_wizard_done(wizard: wizardpkg.Wizard):
            with self.context() as svcs:
                log.info(f"wizard {wizard.name} done")

                if (mode := self.get_state().mode) != Mode.WIZARD:
                    log.warning(f"wizard done but not in wizard mode, current mode: {mode}")
                    return

                svcs.wizards.expect_is_current_and_done(wizard.name)

                match wizard.name:
                    case WizardName.SETUP:
                        log.info("setup wizard done")
                        self._change_mode(Mode.EDIT_SETTINGS)
                    case WizardName.PREFLIGHT:
                        log.info("preflight wizard done")
                        handle_preflight_wizard_done(wizard)
                    case WizardName.SETUP_PHOTON_FEEDER | WizardName.SETUP_STRIP_FEEDER:
                        log.info("setup feeder wizard done")
                        self._change_mode(Mode.EDIT_JOB)
                    case unknown:
                        log.warning(f"unknown wizard done: {unknown}")
                        self._change_mode(Mode.EDIT_SETTINGS)

        self.services.wizards.on_wizard_done(handle_wizard_done)

    def _setup_low_level_services(self):
        with self.context() as svcs:
            log.info("autoconfiguring devices...")
            settings = svcs.settings.simplified()
            has_sim = self._simulator_instance is not None

            if has_sim or not settings.serial_port:
                log.info("attempting to find serial port...")
                settings.serial_port = self._find_serial_port()

            if has_sim or not settings.top_camera_device:
                log.info("attempting to find top camera...")
                settings.top_camera_device = self._find_camera("top")

            if has_sim or not settings.bottom_camera_device:
                log.info("attempting to find bottom camera...")
                settings.bottom_camera_device = self._find_camera("bottom")

            log.info("applying settings to low-level services...")
            svcs.settings.apply(settings)

    def _set_initial_mode(self):
        with self.context() as svcs:
            if svcs.settings.has_settings_file():
                self._change_mode(Mode.MANAGE_PROJECTS)
            else:
                log.warning("no settings file found, starting setup wizard...")
                self.start_setup_wizard()

    def _job_persistence(self):
        yield
        with self.context() as svcs:
            job = svcs.job.get()
            log.info(f"saving project '{job.name}' before exiting...")
            svcs.session.save()

    def reload_config(self):
        log.info("reloading settings & job...")
        with self.context() as svcs:
            svcs.settings.reload_and_apply()
            svcs.session.reload()
        log.success("done reloading")

    def edit_settings(self):
        """Moves the app into edit settings mode."""
        self.get_state().mode.assert_in(
            Mode.EDIT_SETTINGS,
            Mode.MANAGE_PROJECTS,
            Mode.EDIT_JOB,
        )
        self._change_mode(Mode.EDIT_SETTINGS)

    def autoconfigure_serial_port(self):
        with self.context() as svcs:
            settings = svcs.settings.simplified()
            settings.serial_port = self._find_serial_port()
            svcs.settings.apply(settings)

    def _find_serial_port(self):
        if sim := self._simulator_instance:
            log.success(f"found running simulator with PID {sim.pid}, will use simulator port")
            return sim.port

        if port := find_lumen_serial_port():
            log.success(f"found lumen motherboard at {port}")
            return port

        log.warn("no serial port found")
        return None

    def autoconfigure_camera(self, which: Literal["top", "bottom"]):
        with self.context() as svcs:
            settings = svcs.settings.simplified()

            path = self._find_camera(which)

            match which:
                case "top":
                    settings.top_camera_device = path
                case "bottom":
                    settings.bottom_camera_device = path

            svcs.settings.apply(settings)

    def _find_camera(self, which: Literal["top", "bottom"]):
        if sim := self._simulator_instance:
            log.success(f"found running simulator with PID {sim.pid}, will use simulator camera")
            match which:
                case "top":
                    return sim.top_camera_url
                case "bottom":
                    return sim.boardview_camera_url

        for device in cameraio.list_devices():
            if which.lower() in device.name.lower():
                log.success(f"found {which} camera at {device.path} : {device.name}")
                return device.path
        log.warn(f"could not find {which} camera")
        return None

    def manage_projects(self):
        """Saves the current project and move the app back to manage projects mode."""
        with self.context() as svcs:
            self.get_state().mode.assert_in(Mode.EDIT_JOB, Mode.MANAGE_PROJECTS, Mode.EDIT_SETTINGS)
            svcs.session.save()
            self._change_mode(Mode.MANAGE_PROJECTS)

    def load_project(self, name: str):
        """Loads a project and moves the app into edit mode."""
        with self.context() as svcs:
            self.get_state().mode.assert_in(Mode.EDIT_JOB, Mode.MANAGE_PROJECTS)
            svcs.session.load(name)
            self._change_mode(Mode.EDIT_JOB)

    def start_setup_wizard(self):
        with self.context() as svcs:
            self.get_state().mode.assert_in(
                Mode.INITIALIZING,
                Mode.EDIT_SETTINGS,
                Mode.MANAGE_PROJECTS,
                Mode.WIZARD,
            )

            svcs.wizards.start(svcs.setup_wizard)

            self._change_mode(Mode.WIZARD)

    def start_setup_photon_feeeder_wizard(self, feeder_name: str):
        with self.context() as svcs:
            self.get_state().mode.assert_in(Mode.EDIT_JOB)

            svcs.flows.setup_photon_feeder.set_feeder(feeder_name=feeder_name)

            svcs.wizards.start(svcs.setup_photon_feeder_wizard)

            if self.pnp.is_homed():
                log.info("skipping mechanical home")
                svcs.flows.mechanical_home.skip()
            if self.pnp.is_xy_calibrated():
                log.info("skipping visual home")
                svcs.flows.visual_home.skip()

            self._change_mode(Mode.WIZARD)

    def start_setup_strip_feeeder_wizard(self, feeder_name: str):
        with self.context() as svcs:
            self.get_state().mode.assert_in(Mode.EDIT_JOB)

            svcs.flows.setup_strip_feeder.set_feeder(feeder_name=feeder_name)

            svcs.wizards.start(svcs.setup_strip_feeder_wizard)

            if self.pnp.is_homed():
                log.info("skipping mechanical home")
                svcs.flows.mechanical_home.skip()
            if self.pnp.is_xy_calibrated():
                log.info("skipping visual home")
                svcs.flows.visual_home.skip()

            self._change_mode(Mode.WIZARD)

    def start_preflight(self):
        with self.context() as svcs:
            self.get_state().mode.assert_in(Mode.EDIT_JOB, Mode.WIZARD)

            # TODO: This is a temporary solution to ensure we don't constantly fill the disk with images from previous
            # runs, but one reporting in in place we should put together a more robust and comprehensive solution for
            # cleaning up images.
            svcs.images.clean_all()

            svcs.wizards.start(svcs.preflight)

            self._change_mode(Mode.WIZARD)

    def _start_flight(self):
        with self.context() as svcs:
            mode = self.get_state().mode
            mode.assert_in(Mode.EDIT_JOB, Mode.WIZARD, Mode.FLIGHT)

            if mode == Mode.WIZARD:
                svcs.wizards.expect_is_current_and_done("preflight")

            svcs.flight_report.finish()

            svcs.flight.setup()

            svcs.flight_report.start()

            self._change_mode(Mode.FLIGHT)

    def restart_flight(self):
        with self.context() as svcs:
            self.get_state().mode.assert_in(Mode.FLIGHT)

            flight_ = svcs.flight.get()
            if not flight_.is_done:
                msg = "cannot restart flight if flight is not done"
                raise InvalidStateError(msg)

            return self._start_flight()

    def testing__configure_state_as_ready_for_flight(self):
        # NOTE: This is only for testing purposes against the simulator. This allows tests to configure the state of the
        # app as if preflight had already been run, without actually running a flight.

        # Initialize and confirm all feeders
        self.services.feeders.photon.check_presence_all()
        for feeder in self.services.feeders.list_enabled():
            match feeder:
                case feeders.PhotonFeeder():
                    self.services.feeders.photon.confirm(feeder.name)
                case _:
                    pass

        # Setup pnp state
        self.pnp.set_homed()
        self.pnp.set_xy_calibrated()

    def testing__directly_go_to_flight(self):
        # NOTE: This is only for testing purposes against the simulator. This allows tests to skip preflight and
        # proceed directly to flight.
        self.testing__configure_state_as_ready_for_flight()
        return self._start_flight()

    def exit_flight(self):
        with self.context() as svcs:
            self.get_state().mode.assert_in(Mode.FLIGHT)

            flight_ = svcs.flight.get()
            if flight_.outcome is None:
                msg = "cannot exit flight if flight is not done"
                raise InvalidStateError(msg)

            log.info("exiting flight, saving report")

            svcs.flight_report.finish()

            log.info("report saved, returning to edit job...")

            self._change_mode(Mode.EDIT_JOB)
