# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import code

from glimmer.common import app_paths, logging
from glimmer.common.system_info import system_info

from .app.app import App

log = logging.bind(prefix="main")


def main():
    sysinfo = system_info()
    log.debug(
        "system information:",
        hostname=sysinfo.hostname,
        platform=sysinfo.platform,
        python=sysinfo.python_version,
        cpu_cores=sysinfo.cpu_cores,
        memory=sysinfo.memory,
    )
    log.debug(
        "paths:",
        readonly_data=app_paths.readonly_data(),
        config=app_paths.config(),
        state=app_paths.state(),
        cache=app_paths.cache(),
        runtime=app_paths.runtime(),
    )
    logging.flush()

    log.info("creating app...")
    app = App.create()

    log.info("starting app...")
    app.startup()

    log.success("app is alive :)")
    logging.flush()

    try:
        code.interact(
            banner="Interactive console",
            local=dict(
                app=app,
                log=log,
            ),
            local_exit=True,
        )

    except KeyboardInterrupt:
        log.warn("interrupted")

    except Exception:
        log.exception("unexpected, unhandled error while running!")

    finally:
        try:
            log.info("attempting to shutdown gracefully...")
            app.shutdown()
        except Exception:  # noqa: BLE001
            logging.exception("unexpected, unhandled error while stopping")
        else:
            logging.success("shutdown complete")

        logging.flush()
