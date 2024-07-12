# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.jsonrpc import method, service
from glimmer.common.system_info import system_info

from .base import BaseRPCService


@service(name="host")
class HostService(BaseRPCService):
    @method()
    def system_info(self):
        return system_info()

    @method()
    def methods(self):
        """Returns a list of available RPC methods."""
        router = self.server.router
        return {k: v.schema() for k, v in router.methods.items()}
