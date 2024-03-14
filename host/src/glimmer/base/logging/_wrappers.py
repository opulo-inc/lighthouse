# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Wrappers over structlog to enable .success() and some other Glimmer-specific stuff."""

import asyncio
import contextvars
import sys
from collections.abc import Callable, Iterable
from types import FrameType
from typing import Any, Self, TextIO, cast, override

from structlog import BoundLoggerBase, PrintLogger
from structlog.typing import Context, Processor, WrappedLogger


class GlimmerBoundLogger(BoundLoggerBase):
    """Wraps `BoundLoggerBase` with standard log methods and async variants."""

    def __init__(self, logger: WrappedLogger, processors: Iterable[Processor], context: Context):
        super().__init__(logger, processors, context)

    @override
    def bind(self, **new_values: Any) -> Self:
        return cast(Self, super().bind(**new_values))

    @override
    def _proxy_to_logger(self, method_name: str, event: str | None = None, **event_kw: Any):
        self._capture_exc_info(event_kw)
        super()._proxy_to_logger(method_name, event, **event_kw)

    def _capture_exc_info(self, kwargs):
        if kwargs.pop("exc_info", False) and kwargs.get("exception") is None:
            kwargs["exception"] = sys.exc_info()

        if kwargs.pop("stack_info", False) and kwargs.get("stack") is None:
            # sys._getframe is faster than inspect.currentframe()
            stack = sys._getframe(1)  # pyright: ignore[reportPrivateUsage]
            kwargs["stack"] = _prune_stack(stack)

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

    async def _dispatch_to_sync(
        self,
        meth: Callable[..., Any],
        event: str | None,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
    ) -> None:
        """
        Merge contextvars and log using the sync logger in a thread pool.
        """
        ctx = contextvars.copy_context()

        # The exception & stack info must be gathered here, since dispatching it to the
        # async executor will lose context.
        self._capture_exc_info(kwargs)

        await asyncio.get_running_loop().run_in_executor(
            None,
            lambda: ctx.run(lambda: meth(event, *args, **kwargs)),
        )

    async def adebug(self, event: str | None, *args: Any, **kwargs: Any):
        await self._dispatch_to_sync(self.debug, event, args, kwargs)

    async def atrace(self, event: str | None, *args: Any, **kwargs: Any):
        kwargs.setdefault("stack_info", True)
        await self._dispatch_to_sync(self.debug, event, args, kwargs)

    async def ainfo(self, event: str | None, *args: Any, **kwargs: Any):
        await self._dispatch_to_sync(self.info, event, args, kwargs)

    alog = ainfo

    async def awarning(self, event: str | None, *args: Any, **kwargs: Any):
        await self._dispatch_to_sync(self.warning, event, args, kwargs)

    awarn = awarning

    async def asuccess(self, event: str | None, *args: Any, **kwargs: Any):
        await self._dispatch_to_sync(self.success, event, args, kwargs)

    async def aerror(self, event: str | None, *args: Any, **kwargs: Any):
        await self._dispatch_to_sync(self.error, event, args, kwargs)

    acritical = aerror

    async def aexception(self, event: str | None, *args: Any, **kwargs: Any):
        kwargs.setdefault("exc_info", True)
        await self._dispatch_to_sync(self.exception, event, args, kwargs)


class GlimmerPrintLogger(PrintLogger):
    def success(self, message: str) -> None:
        return super().msg(message)


class GlimmerPrintLoggerFactory:
    __slots__ = ("_file",)

    def __init__(self, file: TextIO | None = None):
        super().__init__()
        self._file = file

    def __call__(self, *args: Any) -> PrintLogger:
        return GlimmerPrintLogger(self._file)


def _prune_stack(stack: FrameType, ignores=("structlog", "glimmer.base.logging._wrappers")) -> FrameType:
    """Finds the first frame that isn't part of the logging code"""
    f = stack
    name = f.f_globals.get("__name__") or "?"

    while any(name.startswith(i) for i in ignores):
        if f.f_back is None:
            name = "?"
            break
        f = f.f_back
        name = f.f_globals.get("__name__") or "?"

    return f
