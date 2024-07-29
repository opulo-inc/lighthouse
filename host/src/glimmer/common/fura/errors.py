# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


class FuraError(RuntimeError):
    pass


class CommandNotFoundError(FuraError):
    def __init__(self, name, *args) -> None:
        super().__init__(f"Command {name} not registered", *args)


class ServiceStartError(FuraError):
    def __init__(self, service, *args):
        super().__init__(f"Service {service!r} failed to start")


class ServiceStopError(FuraError):
    def __init__(self, service, *args):
        super().__init__(f"Service {service!r} failed to stop")
