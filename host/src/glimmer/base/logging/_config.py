# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Global configuration for structlog & Glimmer's specialized logging infrastructure."""

import sys

import structlog
from structlog.contextvars import merge_contextvars
from structlog.processors import (
    CallsiteParameter,
    CallsiteParameterAdder,
    TimeStamper,
)

from ._bound_logger import GlimmerBoundLogger
from ._processors import add_log_level, add_thread_native_id, capture_exc_and_stack_info
from ._renderers import NullRenderer, RichRenderer
from ._wrapped_loggers import GlimmerPrintLoggerFactory

_is_running_pytest = "pytest" in sys.modules

_callsite_adder = CallsiteParameterAdder(
    parameters=(
        CallsiteParameter.PATHNAME,
        CallsiteParameter.FUNC_NAME,
        CallsiteParameter.MODULE,
        CallsiteParameter.LINENO,
    ),
    additional_ignores=[
        "glimmer.base.logging._",
    ],
)

if not _is_running_pytest:
    _processors = [
        merge_contextvars,
        add_log_level,
        TimeStamper(fmt="%H:%M", utc=False),
        RichRenderer(),
    ]
else:
    _processors = [NullRenderer()]

GlimmerBoundLogger.eager_processors = [
    capture_exc_and_stack_info,
    _callsite_adder,
    add_thread_native_id,
]

structlog.configure_once(
    processors=_processors,
    wrapper_class=GlimmerBoundLogger,
    context_class=dict,
    logger_factory=GlimmerPrintLoggerFactory(),
    cache_logger_on_first_use=False,
)
