# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.base.jsonrpc import Router, method, service
from glimmer.base.system_info import system_info


@service(name="host")
class HostService:
    def __init__(self, router: Router):
        super().__init__()
        self.router = router

    @method()
    def system_info(self):
        return system_info()

    @method()
    def methods(self):
        """Returns a list of available RPC methods."""
        return {k: v.schema() for k, v in self.router.methods.items()}
