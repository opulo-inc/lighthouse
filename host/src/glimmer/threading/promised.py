# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import threading
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from glimmer.deferred.promise import InvalidStateError, Promise


class PromisedThread(threading.Thread):
    """A thread that provies a Promise for getting the result of the thread."""

    _target: Callable | None = None
    _args: Iterable[Any] = ()
    _kwargs: Mapping[str, Any] | None = None

    def __init__(self, group=None, target=None, name=None, args=(), kwargs=None, *, daemon=None):
        super().__init__(group=group, target=target, name=name, args=args, kwargs=kwargs, daemon=None)
        self.promise = Promise()

    def run(self):
        if self.promise.cancelled:
            return

        if self._target is None:
            self.promise.resolve(None)
            return

        if self._kwargs is None:
            self._kwargs = {}

        try:
            result = self._target(*self._args, **self._kwargs)
            self.promise.resolve(result)
        except InvalidStateError:
            pass
        except BaseException as exc:  # noqa: BLE001
            self.promise.reject(exc)
        finally:
            # Avoid a refcycle if the thread is running a function with
            # an argument that has a member that points to the thread.
            del self._target, self._args, self._kwargs
