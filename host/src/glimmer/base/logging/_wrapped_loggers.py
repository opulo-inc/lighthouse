# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Implementations of structlog's output classes (Wrapped Loggers).
"""

from typing import Any, TextIO

from structlog import PrintLogger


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
