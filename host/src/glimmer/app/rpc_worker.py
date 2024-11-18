# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.fura import AsyncWorkerContext, Fura
from glimmer.common.system_info import system_info
from glimmer.subsystems.rpc.fura_bridge import create_jsonrpc_webapp, setup_jsonrpc_fura_bridge


def setup(fura: Fura, context: AsyncWorkerContext):
    _, jsonrpc, runner = create_jsonrpc_webapp()

    context.run_soon(runner())

    context.register_command("host.system_info", lambda: system_info())
    context.register_command("rpc.methods", lambda: jsonrpc.router.method_schemas)

    async def handle_started():
        # Note: this is done during the started event so that all other subsystems have been setup and their commands
        # can be discovered.
        setup_jsonrpc_fura_bridge(fura=fura, context=context, jsonrpc=jsonrpc)

    context.listen("on_started", handle_started)
