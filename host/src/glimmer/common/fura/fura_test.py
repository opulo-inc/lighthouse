# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading

from glimmer.common.threading.promise import Promise

from .fura import Fura
from .threaded import create_threaded_service
from .types import IServiceContext


def setup_greet_service(context: IServiceContext):
    def handle_say_hello(name):
        context.fire_event("greeted", name)
        return name

    context.register_command("say_hello", handle_say_hello)


def setup_simple_service(context: IServiceContext, flag: threading.Event):
    def handle_on_ready(*args, **kwargs):
        context.execute_command("say_hello", "jim").result()
        flag.set()

    context.listen("on_ready", handle_on_ready)


def test_simple():
    fura = Fura()

    greet_context = create_threaded_service(fura, "greet")
    setup_greet_service(greet_context)

    simple_context = create_threaded_service(fura, "simple")
    on_ready_called = threading.Event()
    setup_simple_service(simple_context, on_ready_called)
    fura.start()

    # Test manually invoking the command
    promise = fura.execute_command("say_hello", "jim")
    assert isinstance(promise, Promise)
    assert promise.result() == "jim"

    # Test events
    fura.fire_event("on_ready")
    assert on_ready_called.wait()

    fura.stop()


def setup_call_into_same_thread(context: IServiceContext, flag: threading.Event):
    def handle_call_into_same_thread():
        return context.execute_command("call_into_same_thread_inner").result()

    def handle_call_into_same_thread_inner():
        context.fire_event("listen_in_same_thread")
        return "okay!"

    def handle_listen_in_same_thread():
        flag.set()

    context.register_command("call_into_same_thread", handle_call_into_same_thread)
    context.register_command("call_into_same_thread_inner", handle_call_into_same_thread_inner)
    context.listen("listen_in_same_thread", handle_listen_in_same_thread)


def test_call_into_same_thread():
    fura = Fura()
    on_event_called = threading.Event()

    setup_call_into_same_thread(create_threaded_service(fura, "call_into_same"), on_event_called)

    fura.start()

    promise = fura.execute_command("call_into_same_thread")
    assert isinstance(promise, Promise)
    assert promise.result() == "okay!"
    assert on_event_called.wait()

    fura.stop()
