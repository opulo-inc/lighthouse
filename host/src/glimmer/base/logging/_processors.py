# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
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
