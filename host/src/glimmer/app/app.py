# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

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

    def start(self):
        logging.info("glimmer is starting...")
        logging.success("glimmer is ready!")

    def run(self):
        while True:
            pass

    def stop(self):
        logging.info("glimmer is stopping...")
        logging.success("all subsystems shutdown successfully")
