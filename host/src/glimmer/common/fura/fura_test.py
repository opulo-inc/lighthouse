# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
import time

import pytest

from glimmer.common.threading.promise import Promise

from .fura import Fura
from .sync_worker import create_sync_worker
from .thread_worker import create_thread_worker
from .types import IWorkerContext


def setup_greet_worker(context: IWorkerContext):
    def handle_say_hello(name):
        context.fire_event("greeted", name)
        return name

    context.register_command("say_hello", handle_say_hello)


def setup_test_worker(context: IWorkerContext):
    run_called = threading.Event()

    def handle_run():
        result = context.execute_command("say_hello", "jim").result()
        run_called.set()
        return result

    context.listen("on_ready", handle_run)

    return run_called


@pytest.mark.parametrize("factory", [create_sync_worker, create_thread_worker])
def test_basics(factory):
    fura = Fura()

    setup_greet_worker(factory(fura, "greet"))
    run_called = setup_test_worker(factory(fura, "test"))
    fura.start()

    # Test invoking a command through the Fura instance
    promise = fura.execute_command("say_hello", "jim")
    assert isinstance(promise, Promise)
    assert promise.result() == "jim"

    # Test firing an event and invoking a command in an event handler
    fura.fire_event("on_ready")
    assert run_called.wait()

    fura.stop()


def setup_error_worker(context: IWorkerContext):
    handler_called = threading.Event()

    def handle_command_error():
        msg = "command error"
        raise RuntimeError(msg)

    def handle_event_error():
        msg = "event error"
        handler_called.set()
        raise RuntimeError(msg)

    context.register_command("command_error", handle_command_error)
    context.listen("event_error", handle_event_error)

    return handler_called


@pytest.mark.parametrize("factory", [create_thread_worker, create_sync_worker])
def test_error_handling_for_commands(factory):
    fura = Fura()
    _ = setup_error_worker(factory(fura, "error"))
    fura.start()

    # An exception while executing a command shouldn't cause a worker-ending exception
    with pytest.raises(RuntimeError, match="command error"):
        fura.execute_command("command_error").result()

    assert fura.check_for_errors() is None

    fura.stop()


@pytest.mark.parametrize("factory", [create_thread_worker, create_sync_worker])
def test_error_handling_for_events(factory, loglady_capture):
    # Likewise, an exception from an event handler shouldn't immediately end the worker, but should
    # log the error

    fura = Fura()
    handler_called = setup_error_worker(factory(fura, "error"))
    fura.start()
    fura.fire_event("event_error")

    assert handler_called.wait()

    time.sleep(0)

    assert fura.check_for_errors() is None
    fura.stop()

    # TODO: Replace this with something better in Loglady.
    captured_logs = "\n".join(record["msg"] for record in loglady_capture)
    assert "unhandled promise rejection" in captured_logs


def setup_self_invoke_worker(context: IWorkerContext):
    def handle_outer():
        return context.execute_command("inner").result()

    def handle_inner():
        context.fire_event("inner_called")
        return "okay!"

    listener_called = threading.Event()

    def handle_inner_called():
        listener_called.set()

    context.register_command("outer", handle_outer)
    context.register_command("inner", handle_inner)
    context.listen("inner_called", handle_inner_called)

    return listener_called


@pytest.mark.parametrize("factory", [create_sync_worker, create_thread_worker])
def test_self_invoke(factory):
    fura = Fura()

    listener_called = setup_self_invoke_worker(factory(fura, "self_invoke"))

    fura.start()

    promise = fura.execute_command("outer")
    assert isinstance(promise, Promise)
    assert promise.result() == "okay!"
    assert listener_called.wait()

    fura.stop()
