# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""High-level interface for communicating over G-code."""

import abc
from typing import override

from glimmer.common.threading.promise import Promise


class AbstractGCodeIO(abc.ABC):
    @abc.abstractmethod
    def send(self, cmd: str) -> Promise[str]:
        raise NotImplementedError


class GCodeIOError(IOError):
    pass


class FatalError(GCodeIOError):
    pass


class CommandError(GCodeIOError):
    pass


class GCodeIOStub(AbstractGCodeIO):
    """A stub implementation of GCodeIO for tests"""

    requests: list[str]
    responses: list[str]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []

    @override
    def send(self, cmd: str) -> Promise[str]:
        self.requests.append(cmd)
        p = Promise[str]()
        p.resolve(self.responses.pop(0))
        return p
