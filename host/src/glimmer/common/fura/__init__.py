# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Global event and service bus, the beating heart of Glimmer.

Fura wrangles the complexity of having multiple, concurrent "processes" (in the computer science sense) that can
communicate with each other via message passing.

More concretely, Fura manages a set of *Workers*. Each worker runs in its own thread and workers can communicate
with each other and the outside world via *events* and *commands*. Events and commands are similar, but distinct:

- Events are *one-to-many*, *unidirectional* messages. Multiple listeners can be attached to an event and these
  listeners are invoked asynchronously and possibly concurrently.
- Commands allow a worker can "call" another worker which can then return some value back to the original caller-
  basically asking the other thread to invoke some function.

Fura can be seen as an internal "RPC", so much so that it's possible to implement an actual RPC service that bridges
some network protocol (like JSON-RPC) to Fura events and commands.

Fura takes inspiration from several existing systems:

- [VSCode's Extension API], especially the `registerCommand` and `executeCommand` patterns. VSCode runs extensions in
  a seprate thread and they all communicate via message passing, which is exactly what Fura does.
- [Home Assistant's Events], as the `hass` application uses a big event bus for _all_ communication between its plethora
  of plugins and integrations **and** uses the same event bus for sending data to the Home Assistant frontend via RPC.

P.S.: *Fura* comes from old norse for "pine tree", as naming it Yggdrasil felt too on the nose and a little overdone.
"""

from .async_worker import AsyncWorkerContext, create_async_worker
from .errors import CommandNotFoundError, FuraError, WorkerStartError, WorkerStopError
from .fura import Fura
from .sync_worker import create_sync_worker
from .thread_worker import create_thread_worker
from .types import CommandHandler, EventHandler, ICommandMiddleware, IEventMiddleware, IWorkerContext

__all__ = [
    "AsyncWorkerContext",
    "CommandHandler",
    "CommandNotFoundError",
    "create_async_worker",
    "create_sync_worker",
    "create_thread_worker",
    "EventHandler",
    "Fura",
    "FuraError",
    "ICommandMiddleware",
    "IEventMiddleware",
    "IWorkerContext",
    "WorkerStartError",
    "WorkerStopError",
]
