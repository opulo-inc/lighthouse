# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Top-level logging module intended to be used by application code.

Contains aliases and shortcuts for quickly doing logging stuff."""

import structlog

from . import _config
from ._bound_logger import GlimmerBoundLogger

_ = _config


def logger(prefix: str | None = None) -> GlimmerBoundLogger:
    return structlog.get_logger(prefix=prefix)


def bind(**kwargs) -> GlimmerBoundLogger:
    return structlog.get_logger().bind(**kwargs)


def debug(event: str, **kwargs):
    logger().debug(event, **kwargs)


def trace(event: str, **kwargs):
    logger().trace(event, **kwargs)


def info(event: str, **kwargs):
    logger().info(event, **kwargs)


log = info


def warning(event: str, **kwargs):
    logger().warning(event, **kwargs)


warn = warning


def error(event: str, **kwargs):
    logger().error(event, **kwargs)


def exception(event: str, **kwargs):
    logger().exception(event, **kwargs)


def success(event: str, **kwargs):
    logger().success(event, **kwargs)


ok = success
