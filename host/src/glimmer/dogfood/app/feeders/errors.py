# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations


class FeederError(Exception):
    pass


class NoDriverError(FeederError):
    def __init__(self, feeder_name: str, feeder_type: str):
        super().__init__(f"No driver found for feeder {feeder_name!r} of type {feeder_type!r}")


class NoFeederError(FeederError):
    def __init__(self, part_name: str):
        super().__init__(f"No feeder found for part {part_name!r}")


class NotEnabledError(FeederError):
    def __init__(self, feeder_name: str):
        super().__init__(f"Feeder {feeder_name!r} is not enabled")


class NotSupportedError(FeederError):
    def __init__(self, feeder_name: str, feeder_type: str, driver_type: str):
        super().__init__(f"Feeder {feeder_name!r} of type {feeder_type!r} is not supported by driver {driver_type!r}")


class InvalidConfigurationError(FeederError):
    def __init__(self, feeder_name: str, message: str):
        super().__init__(f"Feeder {feeder_name!r} has invalid configuration: {message}")


class DriverError(FeederError):
    def __init__(self, msg, cause: Exception, *args: object) -> None:
        super().__init__(f"{msg}: {cause}", *args)
        self.__cause__ = cause


class FeedError(FeederError):
    def __init__(self, feeder_name: str, part_name: str, message: str, cause: Exception | None = None):
        super().__init__(f"Feeder {feeder_name!r} failed to feed part {part_name!r}: {message}")
        self.__cause__ = cause
