# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Callable
from types import MappingProxyType
from typing import Any, Protocol

from glimmer.common.threading.promise import Promise

type EventHandler = Callable[..., None]
type CommandHandler = Callable[..., Any]
type HandlerExecutor = Callable[..., Promise]

type HandlerArgs = tuple[Any]
type HandlerKWArgs = dict[str, Any]
type HandlerTuple = tuple[str, HandlerArgs, HandlerKWArgs]


# TODO: Should these be contextmanagers/generators, like pytest fixtures?
class IEventMiddleware(Protocol):
    def __call__(self, name: str, args: HandlerArgs, kwargs: HandlerKWArgs) -> HandlerTuple | None: ...


class ICommandMiddleware(Protocol):
    def __call__(self, name: str, args: HandlerArgs, kwargs: HandlerKWArgs) -> HandlerTuple | Promise: ...


class IHandlerRegistry(Protocol):
    def add_event_handler(self, name: str, handler: EventHandler) -> None: ...
    def get_event_handlers(self, name: str) -> None | frozenset[EventHandler]: ...
    def add_command_handler(self, name: str, handler: CommandHandler) -> None: ...
    def get_command_handler(self, name: str) -> None | CommandHandler: ...
    def list_command_handlers(self) -> MappingProxyType[str, CommandHandler]: ...


class IServiceHostState(Protocol):
    def start(self) -> bool: ...
    def stop(self) -> bool: ...
    @property
    def is_running(self) -> bool: ...
    @property
    def is_stopped(self) -> bool: ...
    @property
    def has_error(self) -> Exception | None: ...


class IServiceHost(IServiceHostState, Protocol):
    def handle_event(self, name, *args, **kwargs) -> Promise | None: ...
    def handle_command(self, name, *args, **kwargs) -> Promise | None: ...
    def list_commands(self) -> MappingProxyType[str, CommandHandler]: ...


class IServiceContext(Protocol):
    """The collection of utilities private to a service.

    Fura isn't opinionated on how services should be constructed or initialized. Instead, this context allows the user
    to register commands and event listeners that will run within the service's host.

    Likewise, the context provides listen() and fire_event() methods that allow talking to other services. These methods
    can be used throughout the service.
    """

    name: str

    def listen(self, name: str, handler: EventHandler) -> None: ...
    def register_command(self, name: str, handler: CommandHandler) -> None: ...

    def fire_event(self, name: str, *args, **kwargs) -> None: ...
    def execute_command(self, name: str, *args, **kwargs) -> Promise: ...


class SimpleServiceContext(IServiceContext):
    def __init__(self, *, name: str, fire_event, listen, register_command, execute_command):
        super().__init__()
        self.name = name
        self.listen = listen
        self.register_command = register_command
        self.fire_event = fire_event
        self.execute_command = execute_command
