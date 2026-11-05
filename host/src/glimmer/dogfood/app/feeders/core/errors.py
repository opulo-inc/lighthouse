# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations


class FeederError(Exception):
    pass


class NoFeederForPartError(FeederError):
    def __init__(self, part_name: str):
        super().__init__(f"No feeder found for part {part_name!r}")


class NotEnabledError(FeederError):
    def __init__(self, feeder_name: str):
        super().__init__(f"Feeder {feeder_name!r} is not enabled")


class NotPresentError(FeederError):
    def __init__(self, feeder_name: str):
        super().__init__(f"Feeder {feeder_name!r} is not present")


class InvalidConfigError(FeederError):
    def __init__(self, feeder_name: str, message: str | None = None):
        msg = f"Feeder {feeder_name!r} has invalid configuration"
        if message:
            msg = f"{msg}: {message}"
        super().__init__(msg)


class NotReadyError(FeederError):
    def __init__(self, feeder_name: str):
        super().__init__(f"Feeder {feeder_name!r} is not ready")


class DriverError(FeederError):
    def __init__(self, msg, cause: Exception, *args: object) -> None:
        super().__init__(f"{msg}: {cause}", *args)
        self.__cause__ = cause


class FeedError(FeederError):
    def __init__(self, feeder_name: str, part_name: str, message: str, cause: Exception | None = None):
        super().__init__(f"Feeder {feeder_name!r} failed to feed part {part_name!r}: {message}")
        self.__cause__ = cause
