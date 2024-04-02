# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time

from glimmer.base import logging
from glimmer.base.system_info import system_info

from .api import APIServerSubsystem
from .host_api_service import HostAPIService


class App:
    """The top-level application class for Glimmer.

    This is the main task overseeing *all* of Glimmer's various subsystems. App
    is responsible for:
    - Configuring any application-wide settings, such as logging and data persistence
    - Starting the API server
    - Starting the machine manager
    - Starting the machine vision manager
    - Managing all background threads
    """

    def __init__(self):
        super().__init__()
        self.api = APIServerSubsystem()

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

        host_api = HostAPIService()
        self.api.router.register_instance(host_api)

    def start(self):
        logging.info("glimmer is starting...")

        self.api.start()

        logging.success("glimmer is ready!")

    def run(self):
        while True:
            for ss in [self.api]:
                if ss.stopped and ss.error:
                    raise ss.error

            time.sleep(1)

    def stop(self):
        logging.info("glimmer is stopping...")

        self.api.stop()

        logging.success("all subsystems shutdown successfully")
