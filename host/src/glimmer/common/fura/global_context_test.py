# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import cast

from glimmer.common.fura.core import HandlerRegistry
from glimmer.common.fura.types import EventHandler, SimpleServiceContext

from .fura import Fura
from .global_context import current_context, use_context, wrap_context
from .threaded import create_threaded_service


def noop(*_, **__):
    return ...


class ContextHandler:
    def __init__(self):
        super().__init__()
        self.saw_context = None

    def __call__(self, *_, **__):
        self.saw_context = current_context()
        return self.saw_context


def test_use_context():
    context = SimpleServiceContext(
        name="test", fire_event=noop, listen=noop, register_command=noop, execute_command=noop
    )
    handler = ContextHandler()

    with use_context(context):
        assert handler() is context


def test_wrap_context():
    registry = HandlerRegistry()
    base_context = SimpleServiceContext(
        name="test",
        execute_command=noop,
        fire_event=noop,
        listen=registry.add_event_handler,
        register_command=registry.add_command_handler,
    )
    wrapped_context = wrap_context(base_context)

    # Command handlers
    handler = ContextHandler()
    wrapped_context.register_command("has_current_context", handler)
    wrapped_handler = registry.get_command_handler("has_current_context")

    assert wrapped_handler
    assert wrapped_handler() is wrapped_context

    # Event handlers
    handler = ContextHandler()
    wrapped_context.listen("has_current_context", cast(EventHandler, handler))
    wrapped_handlers = registry.get_event_handlers("has_current_context")

    assert wrapped_handlers

    for h in wrapped_handlers:
        h()

    assert handler.saw_context is wrapped_context


def test_full():
    handler = ContextHandler()
    fura = Fura()
    base_context = create_threaded_service(fura, "text")
    context = wrap_context(base_context)
    context.register_command("has_current_context", handler)

    fura.start()

    assert fura.execute_command("has_current_context").result() is context

    fura.stop()
