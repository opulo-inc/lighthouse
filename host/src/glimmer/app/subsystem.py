# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import abc
from abc import abstractmethod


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
