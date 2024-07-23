# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Callable
from typing import Any, Protocol

from glimmer.common.threading.promise import Promise

type IEventHandler = Callable[..., None]
type ICommandHandler = Callable[..., Any]


class ISetupContext(Protocol):
    name: str

    def listen(self, name: str, handler: IEventHandler) -> None: ...
    def register_command(self, name: str, handler: ICommandHandler) -> None: ...


class IRuntimeContext(Protocol):
    def fire_event(self, name: str, *args, **kwargs) -> None: ...
    def execute_command(self, name: str, *args, **kwargs) -> Promise: ...


class IServiceContext(ISetupContext, IRuntimeContext):
    """The API passed along to services.

    Fura isn't opinionated on how services should be constructed or initialized. Instead, this context allows the user
    to register commands and event listeners that will run in the service's context.

    Likewise, the context provides listen() and fire_event() methods that allow talking to other services. These methods
    can be used throughout the service.

    Each service gets its own context.
    """


class SimpleServiceContext(IServiceContext):
    def __init__(self, *, name: str, fire_event, listen, register_command, execute_command):
        super().__init__()
        self.name = name
        self.listen = listen
        self.register_command = register_command
        self.fire_event = fire_event
        self.execute_command = execute_command
