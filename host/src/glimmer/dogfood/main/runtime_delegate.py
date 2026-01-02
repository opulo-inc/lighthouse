# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass, field
from typing import override

from loglady import Logger

from glimmer.common import logging
from glimmer.common.fura.async_worker import create_async_worker
from glimmer.common.fura.fura import Fura
from glimmer.common.fura.thread_worker import create_thread_worker
from glimmer.dogfood.app.app.settings import load_settings
from glimmer.dogfood.main.runtime import IRuntimeDelegate

from . import app_worker, cameraio_worker, rpc_worker


@dataclass
class DogfoodRuntimeDelegate(IRuntimeDelegate):
    log: Logger = field(default_factory=lambda: logging.bind(prefix="bootstrap"), init=False, repr=False)

    @override
    def on_setup(self, fura: Fura):
        self.log.info("loading settings...")

        settings = load_settings()

        self.log.info("setting up workers...")

        # CameraIO worker
        cameraio_context = create_thread_worker(fura, "cameraio")
        cameraio = cameraio_worker.setup(cameraio_context, settings=settings.cameraio)

        # Main application worker, which currently includes the everything down to serial communication.
        app_context = create_thread_worker(fura, "activity")
        app_worker.setup(app_context, settings=settings, cameraio=cameraio)

        # RPC worker
        rpc_context = create_async_worker(fura, "rpc")
        rpc_worker.setup(fura, rpc_context)

    @override
    def on_startup(self) -> None: ...

    @override
    def on_shutdown(self) -> None: ...
