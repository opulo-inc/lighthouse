# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.common import web

from . import managed_images
from .app import App


def setup(app: App, server: web.Server):
    log = server.log

    server.app.add_routes(
        managed_images.web.Handlers(
            reader=app.services.images,
        ).routes(),
    )

    log.debug("web setup, available routes: ")
    for method, path in server.route_info:
        log.debug(f" - {method} {path}")
