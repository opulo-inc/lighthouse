# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import code
import os
import sys
import time

import sentry_sdk
import sentry_sdk.api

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

    with sentry_sdk.new_scope() as scope:
        scope.clear_breadcrumbs()
        scope.set_context(
            "device",
            dict(
                name=sysinfo.hostname,
                model=sysinfo.model,
                arch=sysinfo.cpu_arch,
                memory_size=sysinfo.memory,
                processor_count=sysinfo.cpu_cores,
                cpu_description=sysinfo.cpu_name,
                processor_frequency=sysinfo.cpu_freq,
            ),
        )
        scope.set_context(
            "os",
            dict(
                name=sysinfo.platform,
                version=sysinfo.os_version,
                kernel_name=sysinfo.kernel_name,
                kernel_version=sysinfo.kernel_version,
                distribution_name=sysinfo.os_name,
            ),
        )
        scope.set_context(
            "runtime",
            dict(
                name="Python",
                version=sysinfo.python_version,
            ),
        )
        sentry_sdk.api.capture_message("host startup")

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
