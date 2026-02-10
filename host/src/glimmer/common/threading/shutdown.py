# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import ctypes
import sys
import threading
import traceback
from warnings import warn

from .base import active_threads


def shutdown_managed_threads(*, timeout: float = 5, show_warnings=True):
    """Attempts to cleanly shutdown any managed threads.

    Managed threads are only threads that inherit from .base.BaseThread, it
    doesn't include threads created through other means.
    """
    alive = active_threads()

    if alive and show_warnings:
        warn(f"{len(alive)} managed threads remain at shutdown", stacklevel=2)
        dump_thread_tracebacks({k: v.name for k, v in alive.items()})

    for thread in alive.values():
        if thread.daemonic:
            continue

        try:
            thread.stop(timeout=timeout)
        except TimeoutError as exc:
            if show_warnings:
                warn(exc.args[0], stacklevel=2)

            # Try to force the thread to end via exception
            ident = thread._thread.ident  # type: ignore[reportPrivateUsage]
            if ident is not None:
                raise_exception_in_thread(ident, SystemExit)


def dump_thread_tracebacks(ids_and_names: dict[int, str]):
    for thread_id, frame in sys._current_frames().items():  # type: ignore[reportPrivateUsage]
        if thread_id not in ids_and_names:
            continue

        name = ids_and_names[thread_id]

        print(f"\nThread {name} ({thread_id}):", file=sys.stderr)
        traceback.print_stack(frame, limit=4, file=sys.stderr)
        print("\n\n")


def raise_exception_in_thread(thread_id: int, exc_type: type) -> None:
    """A dangerous, delicious function to attempt to stop a thread.

    This tells the given thread to raise an exception as soon as it can. This
    will not interrupt sleep()s or waits()s, but will interrupt the thread
    as soon as it's awake.
    """
    cthread_id = ctypes.c_ulong(thread_id)
    affected = ctypes.pythonapi.PyThreadState_SetAsyncExc(cthread_id, ctypes.py_object(exc_type))

    if affected == 1:
        return

    # "if it returns a number greater than one, you're in trouble,
    # and you should call it again with exc=NULL to revert the effect"
    ctypes.pythonapi.PyThreadState_SetAsyncExc(cthread_id, None)
    msg = "Unable to call PyThreadState_SetAsyncExc"
    raise SystemError(msg)


# Patch threading._shutdown to attempt to cleanly shutdown any remaining
# managed threads.

_original_shutdown = threading._shutdown  # type: ignore[reportPrivateUsage]


def _shutdown_threads() -> None:
    shutdown_managed_threads()
    _original_shutdown()


threading._shutdown = _shutdown_threads  # pyright: ignore[reportAttributeAccessIssue]
