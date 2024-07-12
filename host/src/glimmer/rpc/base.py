# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import abc
from typing import override

from glimmer.common.jsonrpc import Request, Router


class AbstractRPCServerContext(abc.ABC):
    @property
    @abc.abstractmethod
    def router(self) -> Router:
        raise NotImplementedError

    @abc.abstractmethod
    def notify(self, req: Request) -> None:
        raise NotImplementedError


_EMPTY_CONTEXT_MSG = "No valid context set for service, has register_service() been called?"


class _EmptyRPCServerContext(AbstractRPCServerContext):
    @property
    @override
    def router(self):
        raise ValueError(_EMPTY_CONTEXT_MSG)

    @override
    def notify(self, req):
        raise ValueError(_EMPTY_CONTEXT_MSG)


class BaseRPCService:
    server: AbstractRPCServerContext

    def __init__(self):
        self.server = _EmptyRPCServerContext()
        super().__init__()

    async def setup(self):
        pass
