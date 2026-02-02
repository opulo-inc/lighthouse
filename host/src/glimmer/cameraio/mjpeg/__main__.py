# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Uses MJPEGStream to emulate ustreamer connected to a "virtual" camera.
"""

import asyncio

from aiohttp import web

from glimmer.common import logging
from glimmer.common.web import WebAppRunner

from . import _ustreamer_compat
from .stream import MJPEGStream

LOG = logging.bind(prefix="main")


def _main():
    parser = _ustreamer_compat.create_options_parser()

    args, _ = parser.parse_known_args()
    options = _ustreamer_compat.Options.model_validate(args, from_attributes=True)

    LOG.info("parsed options", options=options)

    app = web.Application()

    stream = MJPEGStream()
    stream.state_response.result = _ustreamer_compat.StateResult.from_options(options)
    _ = app.add_routes(stream.routes())

    runner = WebAppRunner(
        app=app,
        log=logging.bind(prefix="runner"),
        host=options.host if options.host else "127.0.0.1",
        port=options.port if options.port else 8080,
    )

    LOG.success(f"new frames can be sent using `http post http://{runner.host}:{runner.port}/send @file.jpg`")

    try:
        asyncio.run(runner(), debug=True)

    except (asyncio.CancelledError, web.GracefulExit) as err:
        LOG.info("stopping", reason=err)

    except BaseException:
        LOG.exception("unexpected error")

    LOG.success("finished")


if __name__ == "__main__":
    _main()
