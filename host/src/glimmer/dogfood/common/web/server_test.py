# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.common import lifespan

from .server import Server


def test_empty_lifespan():
    # This test can catch gremlins that appear in startup/shutdown
    server = Server()
    with lifespan.enter(server):
        pass

    assert server.is_running is False
