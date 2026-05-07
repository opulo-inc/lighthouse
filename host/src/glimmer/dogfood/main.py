# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import code
import dataclasses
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

_SENTRY_DSN = os.environ.get("GLIMMER_SENTRY_DSN", os.environ.get("SENTRY_DSN", None))
_PORT = int(os.environ.get("GLIMMER_HOST_PORT", "8001"))

log = logging.named("main")


def main():
    sentry_sdk.init(
        dsn=_SENTRY_DSN,
        traces_sample_rate=1,
        auto_session_tracking=False,  # NOTE: GlitchTip does not support sessions
        enable_logs=True,
    )

    if _SENTRY_DSN:
        log.info(f"sentry enabled, sending events to '{_SENTRY_DSN}'")
    else:
        log.info("sentry disabled, no DSN provided")

    sysinfo = system_info()
    log.debug("system information:", **dataclasses.asdict(sysinfo))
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
        attributes=dataclasses.asdict(sysinfo),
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
