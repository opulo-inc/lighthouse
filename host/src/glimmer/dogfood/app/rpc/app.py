# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from glimmer.dogfood.app import App, AppState
from glimmer.dogfood.common import rpc


@rpc.controller(prefix="app")
@dataclass(kw_only=True, repr=False, slots=True)
class AppController:
    rpcsvc: Final[rpc.IService]
    app: Final[App]

    def __post_init__(self):
        def notify_changed(state: AppState):
            self.rpcsvc.notify("app", state)

        notify_changed(self.app.get_state())
        self.app.on_state_changed(notify_changed)

    @rpc.method
    async def get(self) -> AppState:
        return self.app.get_state()

    @rpc.method
    def reload_config(self) -> None:
        self.app.reload_config()

    @rpc.method
    def edit_settings(self) -> None:
        self.app.edit_settings()

    @rpc.method
    def autoconfigure_serial_port(self):
        self.app.autoconfigure_serial_port()

    @rpc.method
    def autoconfigure_camera(self, which: Literal["top", "bottom"]):
        self.app.autoconfigure_camera(which)

    @rpc.method
    def start_setup_wizard(self) -> None:
        self.app.start_setup_wizard()

    @rpc.method
    def manage_projects(self) -> None:
        self.app.manage_projects()

    @rpc.method
    def load_project(self, name: str) -> None:
        self.app.load_project(name)

    @rpc.method
    def start_setup_photon_feeder_wizard(self, feeder_name: str) -> None:
        self.app.start_setup_photon_feeeder_wizard(feeder_name)

    @rpc.method
    def start_setup_strip_feeder_wizard(self, feeder_name: str) -> None:
        self.app.start_setup_strip_feeeder_wizard(feeder_name)

    @rpc.method
    def start_preflight(self) -> None:
        self.app.start_preflight()

    @rpc.method
    def restart_flight(self) -> None:
        self.app.restart_flight()

    @rpc.method
    def internal_direct_start_flight(self) -> None:
        self.app.testing__directly_go_to_flight()

    @rpc.method
    def exit_flight(self) -> None:
        self.app.exit_flight()
