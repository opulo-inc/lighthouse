# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import code
import os
import sys
import time

import sentry_sdk
import sentry_sdk.logger

from glimmer.common import app_paths, lifespan, logging
from glimmer.common.system_info import system_info
from glimmer.dogfood.common import rpc, web

from . import app
from .app import rpc as app_rpc
from .app import web as app_web

_PORT = int(os.environ.get("GLIMMER_HOST_PORT", "8001"))

log = logging.named("main")

sentry_sdk.init(
    traces_sample_rate=1,
    auto_session_tracking=False,  # NOTE: GlitchTip does not support sessions
)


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

    sentry_sdk.logger.info(
        "host starting up",
        attributes={
            "device.name": sysinfo.hostname,
            "device.model": sysinfo.model,
            "device.arch": sysinfo.cpu_arch,
            "device.memory_size": sysinfo.memory,
            "device.processor_count": sysinfo.cpu_cores,
            "device.cpu_description": sysinfo.cpu_name,
            "device.processor_frequency": sysinfo.cpu_freq,
            "os.name": sysinfo.platform,
            "os.version": sysinfo.os_version,
            "os.kernel_name": sysinfo.kernel_name,
            "os.kernel_version": sysinfo.kernel_version,
            "os.distribution_name": sysinfo.os_name,
            "runtime.name": "Python",
            "runtime.version": sysinfo.python_version,
        },
    )

    log.info("creating app...")

    app_ = app.App.create()

    # TODO: Does it make sense to make this an optional part of App? Kinda like a plugin?
    log.info("creating web and rpc server...")
    web_ = web.Server(port=_PORT)
    rpc_ = rpc.Service.create_with_server(web_)

    app_web.setup(app_, web_)
    app_rpc.setup(app_, rpc_)

    with lifespan.Stack() as stack:
        log.info("starting app...")
        stack.enter(app_)

        log.info("starting web and rpc...")
        stack.enter(web_)
        stack.enter(rpc_)

        log.success("app is alive and ready:)")

        logging.flush()

        try:
            if sys.stdin.isatty():
                code.interact(
                    banner="Interactive console",
                    local=dict(
                        app=app_,
                        log=log,
                    ),
                    local_exit=True,
                )
            else:
                log.info("non-interactive, running until interrupted")
                while True:
                    time.sleep(3600)

        except KeyboardInterrupt:
            log.warn("interrupted")

        except Exception as err:
            log.exception("unexpected, unhandled error while running!")
            sentry_sdk.capture_exception(err)
