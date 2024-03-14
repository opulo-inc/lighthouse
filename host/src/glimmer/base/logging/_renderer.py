# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Rich-based log renderer.

This is mostly based on structlog's built-in renderer as well as rich.logging,
with some project-specific salt added.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from types import ModuleType

import rich
import rich.console
import rich.containers
import rich.highlighter
import rich.pretty
import rich.table
import rich.text
import rich.theme
import rich.traceback
from structlog.typing import EventDict, WrappedLogger

from ._emoji import thread_emoji
from ._stacktrace import Stacktrace

_NAME_TO_EMOJI = {
    "error": "🔴",
    "warning": "🟡",
    "success": "🟢",
    "info": "⚪️",
    "debug": "⚫️",
    "notset": "",
}

_THEME = rich.theme.Theme(
    {
        "log.time": "dim white",
        "log.thread": "default",
        "log.level": "default",
        "log.msg.error": "bold red",
        "log.msg.warning": "yellow",
        "log.msg.success": "green",
        "log.msg.info": "default",
        "log.msg.debug": "default",
        "log.keys": "italic grey70",
        "log.values": "italic",
        "log.path": "cyan",
        "traceback.border": "red",
        "stacktrace.border": "cyan",
        "stacktrace.title": "cyan",
        "stacktrace.title.filename": "magenta",
        "stacktrace.title.lineno": "aquamarine1",
        "stacktrace.title.function": "chartreuse1",
    }
)


@dataclass
class ExceptionFormatter:
    width: int | None = 100
    extra_lines: int = 1
    theme: str | None = "github-dark"
    word_wrap: bool = False
    show_locals: bool = True
    locals_max_length: int = 10
    locals_max_string: int = 80
    locals_hide_dunder: bool = True
    locals_hide_sunder: bool = False
    indent_guides: bool = True
    suppress: Iterable[str | ModuleType] = ()
    max_frames: int = 100

    def __call__(self, exc_info) -> rich.traceback.Traceback:
        return rich.traceback.Traceback.from_exception(
            *exc_info,
            width=self.width,
            extra_lines=self.extra_lines,
            theme=self.theme,
            word_wrap=self.word_wrap,
            show_locals=self.show_locals,
            locals_max_length=self.locals_max_length,
            locals_max_string=self.locals_max_string,
            locals_hide_dunder=self.locals_hide_dunder,
            locals_hide_sunder=self.locals_hide_sunder,
            indent_guides=self.indent_guides,
            suppress=self.suppress,
            max_frames=self.max_frames,
        )


class RichRenderer:
    def __init__(self, *, exception_formatter: ExceptionFormatter | None = None):
        super().__init__()

        if exception_formatter is None:
            exception_formatter = ExceptionFormatter()
        self.exception_formatter = ExceptionFormatter()

        self.console = rich.console.Console(theme=_THEME)
        self._last_timestamp = None
        self._last_callsite = None
        self._highlighter = rich.highlighter.ReprHighlighter()

    def __call__(self, logger: WrappedLogger, method: str, event_dict: EventDict) -> str:
        c = self.console

        stack = event_dict.pop("stack", None)
        exc = event_dict.pop("exception", None)

        prefix = event_dict.pop("prefix", None)
        icon = event_dict.pop("icon", "●" if prefix else "")
        timestamp = event_dict.pop("timestamp")
        level = event_dict.pop("level")
        thread_id = event_dict.pop("thread_native_id")
        _ = event_dict.pop("thread_name")
        emoji = thread_emoji(thread_id)
        event = event_dict.pop("event")
        callsite = _format_callsite(event_dict)

        if timestamp == self._last_timestamp:
            timestamp = "." * len(timestamp)
        else:
            self._last_timestamp = timestamp

        if callsite.plain == self._last_callsite:
            callsite = "."
        else:
            self._last_callsite = callsite.plain

        if icon:
            icon = f" {icon} "

        event_text = rich.text.Text.from_markup(
            text=f"{prefix if prefix else ""}{icon}{event} ", style=f"log.msg.{level}"
        )

        message = rich.text.Text.assemble(
            event_text,
            *_format_entries(self._highlighter, event_dict),
        )

        message = rich.containers.Renderables([message])

        table = rich.table.Table.grid(padding=(0, 1), expand=True)
        table.add_column(style="log.time")
        table.add_column(style="log.thread", width=2)
        table.add_column(style="log.level", width=2)
        table.add_column(ratio=1, overflow="fold")
        table.add_column(style="log.path", max_width=30 if not exc else 25, justify="right")

        if exc:
            message.append(self.exception_formatter(exc))

        if stack:
            message.append(Stacktrace(stack))

        table.add_row(
            timestamp,
            rich.text.Text(text=emoji, style=f"link file:///proc/{thread_id}"),
            _NAME_TO_EMOJI.get(level),
            message,
            callsite,
        )

        with c.capture() as cap:
            c.print(table)

        return cap.get().rstrip("\n")


def _format_callsite(event_dict: EventDict):
    pathname = event_dict.pop("pathname")
    func_name = event_dict.pop("func_name")
    module = event_dict.pop("module")
    lineno = event_dict.pop("lineno")
    return rich.text.Text(f"{module}:{func_name}()", style=f"link file://{pathname}:{lineno}")


def _format_entries(highlight, event_dict: EventDict):
    for k, v in event_dict.items():
        yield rich.text.Text(f"{k}=", "log.keys")
        match v:
            case bool():
                yield rich.text.Text("true", "repr.bool_true") if v else rich.text.Text("false", "repr.bool_false")
            case None:
                yield rich.text.Text("none", "repr.none")
            case _:
                yield highlight(repr(v))
        yield " "


class NullRenderer:
    def __call__(self, logger: WrappedLogger, method: str, event_dict: EventDict) -> str:
        return ""
