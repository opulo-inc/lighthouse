# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation of structlog's BoundLoggerBase that adds success())"""

import asyncio
import contextvars
from collections.abc import Iterable
from typing import Any, ClassVar, Self, cast, override

from structlog import BoundLoggerBase
from structlog.typing import Context, Processor, WrappedLogger


class GlimmerBoundLogger(BoundLoggerBase):
    """Wraps `BoundLoggerBase` with standard log methods and async variants."""

    eager_processors: ClassVar[Iterable[Processor]] = []

    def __init__(
        self,
        logger: WrappedLogger,
        processors: Iterable[Processor],
        context: Context,
    ):
        super().__init__(logger, processors, context)

    @override
    def bind(self, **new_values: Any) -> Self:
        return cast(Self, super().bind(**new_values))

    @override
    def _proxy_to_logger(self, method_name: str, event: str | None = None, **event_kw: Any):
        event_kw = self._run_eager_procesors(method_name, event_kw)
        super()._proxy_to_logger(method_name, event, **event_kw)

    def _run_eager_procesors(self, method_name: str, event_dict: Any):
        for proc in self.eager_processors:
            event_dict = proc(self._logger, method_name, event_dict)
        return event_dict

    def debug(self, event: str | None, *args: Any, **kwargs: Any):
        return self._proxy_to_logger("debug", event, *args, **kwargs)

    def trace(self, event: str | None, *args: Any, **kwargs: Any):
        kwargs.setdefault("stack_info", True)
        return self._proxy_to_logger("debug", event, *args, **kwargs)

    def info(self, event: str | None, *args: Any, **kwargs: Any):
        return self._proxy_to_logger("info", event, *args, **kwargs)

    log = info
    __call__ = info

    def warning(self, event: str | None, *args: Any, **kwargs: Any):
        return self._proxy_to_logger("warning", event, *args, **kwargs)

    warn = warning

    def success(self, event: str | None, *args: Any, **kwargs: Any):
        return self._proxy_to_logger("success", event, *args, **kwargs)

    def error(self, event: str | None, *args: Any, **kwargs: Any):
        return self._proxy_to_logger("error", event, *args, **kwargs)

    critical = error

    def exception(self, event: str | None, *args: Any, **kwargs: Any):
        kwargs.setdefault("exc_info", True)
        return self._proxy_to_logger("error", event, *args, **kwargs)

    async def _async_proxy_to_logger(
        self,
        method_name: str,
        event: str | None,
        *args: Any,
        **event_kw: Any,
    ) -> None:
        """
        Merge contextvars and log using the sync logger in a thread pool.
        """
        ctx = contextvars.copy_context()

        # Run eager processors before handing the logging off to the worker thread, this allows
        # processors to accurate capture exception, stack, callsite, and thread info.
        event_kw = self._run_eager_procesors(method_name, event_kw)

        proxy_to = super()._proxy_to_logger

        await asyncio.get_running_loop().run_in_executor(
            None,
            lambda: ctx.run(lambda: proxy_to(method_name, event, **event_kw)),
        )

    async def adebug(self, event: str | None, *args: Any, **kwargs: Any):
        await self._async_proxy_to_logger("debug", event, *args, **kwargs)

    async def atrace(self, event: str | None, *args: Any, **kwargs: Any):
        kwargs.setdefault("stack_info", True)
        await self._async_proxy_to_logger("debug", event, *args, **kwargs)

    async def ainfo(self, event: str | None, *args: Any, **kwargs: Any):
        await self._async_proxy_to_logger("info", event, *args, **kwargs)

    alog = ainfo

    async def awarning(self, event: str | None, *args: Any, **kwargs: Any):
        await self._async_proxy_to_logger("warning", event, *args, **kwargs)

    awarn = awarning

    async def asuccess(self, event: str | None, *args: Any, **kwargs: Any):
        await self._async_proxy_to_logger("success", event, *args, **kwargs)

    async def aerror(self, event: str | None, *args: Any, **kwargs: Any):
        await self._async_proxy_to_logger("error", event, *args, **kwargs)

    acritical = aerror

    async def aexception(self, event: str | None, *args: Any, **kwargs: Any):
        kwargs.setdefault("exc_info", True)
        await self._async_proxy_to_logger("error", event, *args, **kwargs)
