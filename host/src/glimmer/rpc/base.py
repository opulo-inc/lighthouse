# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import abc

from glimmer.base.jsonrpc import Request, Router


class AbstractRPCServerContext(abc.ABC):
    @property
    @abc.abstractmethod
    def router(self) -> Router:
        raise NotImplementedError

    @abc.abstractmethod
    def notify(self, req: Request) -> None:
        raise NotImplementedError


class BaseRPCService:
    server: AbstractRPCServerContext

    def __init__(self, server: AbstractRPCServerContext):
        super().__init__()
        self.server = server

    async def setup(self):
        pass
