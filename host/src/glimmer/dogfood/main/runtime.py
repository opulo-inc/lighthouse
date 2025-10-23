# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time
from dataclasses import dataclass, field
from typing import Protocol

from loglady import Logger
from loglady.thread_capture import thread_emoji

from glimmer.common import logging
from glimmer.common import app_paths
from glimmer.common.fura import Fura
from glimmer.common.system_info import system_info
from glimmer.common.threading.base import active_threads


class IRuntimeDelegate(Protocol):
    def on_setup(self, fura: Fura) -> None:
        """Setup the application, create resources and workers."""
        ...

    def on_startup(self) -> None:
        """Called after the runtime has started all workers, but before the main loop starts."""
        ...

    def on_shutdown(self) -> None:
        """Called after the runtime has stopped all workers and is shutting down."""
        ...


@dataclass
class Runtime:
    delegate: IRuntimeDelegate
    fura: Fura = field(default_factory=lambda: Fura(), init=False)
    log: Logger = field(default_factory=lambda: logging.bind(prefix="runtime"), init=False, repr=False)

    def main(self):
        try:
            self._setup()
            self._startup()
            self._run()

        except KeyboardInterrupt:
            logging.info("interrupted")

        except Exception:  # noqa: BLE001
            logging.exception("unexpected, unhandled error while running!")

        finally:
            try:
                self._shutdown()
            except Exception:  # noqa: BLE001
                logging.exception("unexpected, unhandled error while stopping")
            else:
                logging.success("runner stopped cleanly")
            logging.flush()

        logging.flush()

    def _setup(self, *, enable_repl=False):
        sysinfo = system_info()

        self.log.debug(
            "system information:",
            hostname=sysinfo.hostname,
            platform=sysinfo.platform,
            python=sysinfo.python_version,
            cpu_cores=sysinfo.cpu_cores,
            memory=sysinfo.memory,
        )

        self.log.debug(
            "paths:",
            readonly_data=app_paths.readonly_data(),
            config=app_paths.config(),
            state=app_paths.state(),
            cache=app_paths.cache(),
            runtime=app_paths.runtime(),
        )

        self.delegate.on_setup(fura=self.fura)

        # Write any pending logs out immediately.
        logging.flush()

    def _startup(self):
        self.log.info("starting workers...")
        self.fura.start()
        self.log.debug("worker threads:")
        for thread in active_threads().values():
            emoji = thread_emoji(thread.id)
            self.log.debug(f"{emoji} - {thread.name} - {thread.id}")
        logging.flush()

        self.fura.fire_event("on_start")
        self.fura.fire_event("on_started")

        if err := self.fura.check_for_errors():
            raise err

        self.delegate.on_startup()

    def _run(self):
        self.log.success("ready!")
        self.fura.fire_event("on_ready")

        while True:
            if err := self.fura.check_for_errors():
                raise err

            time.sleep(3)

    def _shutdown(self):
        self.log.info("stopping all workers...")

        self.fura.fire_event("on_stop")
        # TODO: Temporary hack to let workers process on_stop message.
        time.sleep(1)
        self.fura.stop()

        self.delegate.on_shutdown()

        self.log.success("all workers shutdown successfully")
