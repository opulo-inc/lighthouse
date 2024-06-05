# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import abc
from abc import abstractmethod
from typing import override


class AbstractSubsystem(abc.ABC):
    def __init__(self):
        super().__init__()

    @abstractmethod
    def setup(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def start(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def stop(self) -> None:
        raise NotImplementedError

    @property
    @abstractmethod
    def stopped(self) -> bool:
        raise NotImplementedError

    @property
    @abstractmethod
    def started(self) -> bool:
        raise NotImplementedError

    @property
    @abstractmethod
    def error(self) -> Exception | None:
        raise NotImplementedError

    @classmethod
    def name(cls):
        return cls.__name__


class SimpleSubsystem(AbstractSubsystem):
    _started: bool
    _error: Exception | None

    def __init__(self):
        super().__init__()
        self._started = False
        self._error = None

    @override
    def setup(self):
        pass

    @override
    def start(self) -> None:
        self._started = True

    @override
    def stop(self) -> None:
        self._started = False

    @property
    @override
    def stopped(self) -> bool:
        return not self._started

    @property
    @override
    def started(self) -> bool:
        return self._started

    @property
    @override
    def error(self) -> Exception | None:
        return self._error
