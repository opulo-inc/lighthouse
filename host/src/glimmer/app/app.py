# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time

from glimmer.app.api import APIServerSubsystem
from glimmer.base import logging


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
