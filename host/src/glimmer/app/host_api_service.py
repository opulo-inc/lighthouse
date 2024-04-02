# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.base.jsonrpc import method, service
from glimmer.base.system_info import system_info


@service(name="host")
class HostAPIService:
    def __init__(self):
        super().__init__()

    @method()
    def system_info(self):
        return system_info()
