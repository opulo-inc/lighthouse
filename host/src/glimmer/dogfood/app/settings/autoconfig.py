from dataclasses import dataclass, field
from typing import Literal

from glimmer import cameraio, simulator
from glimmer.common import logging
from glimmer.machineio.lumen import find_lumen_serial_port

from .model import SimplifiedSettings
from .service import Service

log = logging.named("settings.autoconfig")


@dataclass(slots=True, kw_only=True)
class Autoconfig:
    settings: Service
    sim: simulator.RunningInstance | None = field(default_factory=simulator.get_running_instance)

    def autoconfig_all(self) -> SimplifiedSettings:
        log.info("finding and configuring devices...")
        settings = self.settings.simplified()
        self.sim = simulator.get_running_instance()
        has_sim = self.sim is not None

        if has_sim or not settings.serial_port:
            log.info("attempting to find serial port...")
            settings.serial_port = self.find_serial_port()

        if has_sim or not settings.top_camera_device:
            log.info("attempting to find top camera...")
            settings.top_camera_device = self.find_camera("top")

        if has_sim or not settings.bottom_camera_device:
            log.info("attempting to find bottom camera...")
            settings.bottom_camera_device = self.find_camera("bottom")

        return settings

    def autoconfig_serial_port(self):
        settings = self.settings.simplified()
        settings.serial_port = self.find_serial_port()
        return settings

    def find_serial_port(self):
        if sim := self.sim:
            log.success(f"found running simulator with PID {sim.pid}, will use simulator port at {sim.port}")
            return sim.port

        if port := find_lumen_serial_port():
            log.success(f"found lumen motherboard at {port}")
            return port

        log.warn("no serial port found")
        return None

    def autoconfig_camera(self, which: Literal["top", "bottom"]):
        settings = self.settings.simplified()

        path = self.find_camera(which)

        match which:
            case "top":
                settings.top_camera_device = path
            case "bottom":
                settings.bottom_camera_device = path

        return settings

    def find_camera(self, which: Literal["top", "bottom"]):
        if sim := self.sim:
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
