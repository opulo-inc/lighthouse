# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass
from typing import override

from .base import BaseThread


@dataclass
class LoopingThread(BaseThread):
    """Runs the given function in a loop in a separate thread, until stop()
    is called or the thread's promise is settled."""

    @override
    def _main(self):
        while not self.promise.settled:
            try:
                self._fn(*self._args, **self._kwargs)
            except BaseException as exc:  # noqa: BLE001
                if not self.promise.settled:
                    self.promise.reject(exc)
                break

        del self._fn, self._args, self._kwargs
