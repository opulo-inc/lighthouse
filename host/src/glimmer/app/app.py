# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import dataclasses
import time

from glimmer.app.machine import MachineSubsystem
from glimmer.app.rpc.machine import MachineService
from glimmer.base import logging
from glimmer.base.jsonrpc.messages import Request
from glimmer.base.system_info import system_info

from .rpc import RPCServerSubsystem
from .rpc.host import HostService


@dataclasses.dataclass
class Subsystems:
    rpc: RPCServerSubsystem
    machine: MachineSubsystem

    def __iter__(self):
        for f in dataclasses.fields(self):
            yield getattr(self, f.name)


class App:
    """The top-level application class for Glimmer.

    This is the main task overseeing *all* of Glimmer's various subsystems. App
    is responsible for:
    - Configuring any application-wide settings, such as logging and data persistence
    - Starting the RPC server
    - Starting the machine manager
    - Starting the machine vision manager
    - Managing all background threads
    """

    subsystems: Subsystems

    def __init__(self):
        super().__init__()
        self.subsystems = Subsystems(
            rpc=RPCServerSubsystem(),
            machine=MachineSubsystem(),
        )

    def setup(self):
        logging.info("glimmer is setting everything up...")

        sysinfo = system_info()

        logging.debug(
            "system information:",
            hostname=sysinfo.hostname,
            platform=sysinfo.platform,
            python=sysinfo.python_version,
            cpu_cores=sysinfo.cpu_cores,
            memory=sysinfo.memory,
        )

        for ss in self.subsystems:
            ss.setup()
            logging.debug(f"{ss.name()} setup")

        self._register_rpcs()

    def _register_rpcs(self):
        router = self.subsystems.rpc.router

        router.register_instance(HostService(router=router))
        router.register_instance(MachineService(machine=self.subsystems.machine))

        logging.debug(f"available RPC methods: {", ".join(router.methods.keys())}")

    def start(self):
        logging.info("glimmer is starting...")

        for ss in self.subsystems:
            ss.start()
            logging.debug(f"{ss.name()} started")

        logging.success("glimmer is ready!")

    def run(self):
        while True:
            for ss in self.subsystems:
                if ss.stopped and ss.error:
                    raise ss.error

            time.sleep(5)

            self.subsystems.rpc.notify(Request(method="event.heartbeat", params=dict(ts=time.monotonic())))

    def stop(self):
        logging.info("glimmer is stopping...")

        for ss in self.subsystems:
            ss.stop()
            logging.debug(f"{ss.name()} stopped")

        logging.success("all subsystems shutdown successfully")
