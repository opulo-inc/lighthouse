# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import sys
import threading
from types import FrameType
from typing import Any

from structlog.typing import EventDict


def add_log_level(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """
    structlog processor to add the log level under the "level" key.
    """
    if method_name == "critical":
        method_name = "error"
    elif method_name == "warn":
        method_name = "warning"
    elif method_name == "exception":
        method_name = "error"

    event_dict["level"] = method_name

    return event_dict


def add_thread_native_id(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    current_thread = threading.current_thread()
    event_dict["thread_native_id"] = current_thread.native_id
    event_dict["thread_name"] = current_thread.name
    return event_dict


def capture_exc_and_stack_info(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    if event_dict.pop("exc_info", False) and event_dict.get("exception") is None:
        event_dict["exception"] = sys.exc_info()

    if event_dict.pop("stack_info", False) and event_dict.get("stack") is None:
        # sys._getframe is faster than inspect.currentframe()
        stack = sys._getframe(1)  # pyright: ignore[reportPrivateUsage]
        event_dict["stack"] = _prune_stack(stack)

    return event_dict


def _prune_stack(stack: FrameType, ignores=("structlog", "glimmer.base.logging.")) -> FrameType:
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
