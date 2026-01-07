# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common import system_info
from glimmer.common.jsonrpc.websocket import WSJSONRPCPlugin


def register_controllers(jsonrpc: WSJSONRPCPlugin):
    jsonrpc.router.register_function(handle_system_info, "host.system_info")


def handle_system_info() -> system_info.SystemInfo:
    return system_info.system_info()
