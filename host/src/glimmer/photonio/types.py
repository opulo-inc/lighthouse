# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum

import pydantic


class PhotonError(Exception):
    def __init__(self, msg: str | None = None, *args):
        if msg is None:
            msg = self.__doc__
        super().__init__(msg, *args)


class PhotonProtocolError(PhotonError):
    """Unexpected error with the Photon protocol"""


class PhotonNoReplyError(PhotonError):
    """No feeder replied to the command"""


class PhotonFeederError(PhotonError):
    """The feeder did not respond as expected"""


class PhotonFeedError(PhotonError):
    """An error occurred while feeding"""

    result: FeedResult

    def __init__(self, result: FeedResult, *args):
        super().__init__(*args)
        self.result = result


class FeedResult(enum.StrEnum):
    success = enum.auto()
    busy = enum.auto()
    timeout = enum.auto()
    invalid_length = enum.auto()
    couldnt_reach = enum.auto()
    unknown_error = enum.auto()

    def __bool__(self):
        return self == FeedResult.success

    def assert_success(self, *args):
        if not self:
            raise self.as_error(*args)

    def as_error(self, *args) -> PhotonFeedError:
        return PhotonFeedError(self, *args)


class FeederState(pydantic.BaseModel):
    address: int = 0
    present: bool = False
    uuid: str | None = None
    initialized: bool = False
    protocol_version: int | None = None
    feeding: bool = False
    distance_fed: int = 0
    last_feed_result: FeedResult | None = None

    def reset(self):
        self.present = False
        self.uuid = None
        self.initialized = False
        self.protocol_version = None
        self.feeding = False
        self.distance_fed = 0
        self.last_feed_result = None
