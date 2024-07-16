# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.jsonrpc import method, service
from glimmer.common.system_info import system_info


@service(name="host")
class HostRPC:
    def __init__(self, rpc_server):
        super().__init__()
        self.rpc_server = rpc_server

    @method()
    def system_info(self):
        return system_info()

    @method()
    def methods(self):
        """Returns a list of available RPC methods."""
        router = self.rpc_server.router
        return {k: v.schema() for k, v in router.methods.items()}
