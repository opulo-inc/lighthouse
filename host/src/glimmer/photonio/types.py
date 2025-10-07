# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
import struct
from dataclasses import dataclass

import pydantic

from .packets import Command, Header, Response


@dataclass(kw_only=True, slots=True)
class PhotonError(Exception):
    """Photon error"""

    summary: str
    feeder_address: int = 0
    command: Command | None = None
    response: Header | Response | None = None

    def __post_init__(self):
        if self.command is not None:
            self.feeder_address = self.command.to_addr

        parts = ",".join(
            filter(
                None,
                (
                    f"address={self.feeder_address:#02x}",
                    f"command={self.command.command_name}" if self.command else None,
                ),
            )
        )

        msg = f"{self.__doc__}: {self.summary} ({parts})"

        self.args = (msg,)


@dataclass(kw_only=True, slots=True)
class PhotonProtocolError(PhotonError):
    """Protocol error"""

    @classmethod
    def create_invalid_packet_header(cls, *, command: Command, response_data: bytes, cause: ValueError | struct.error):
        return cls(
            summary=f"invalid packet header data 0x{response_data.hex()}: {cause!r}",
            command=command,
        )

    @classmethod
    def create_invalid_packet_id(cls, *, command: Command, response: Header):
        return cls(
            summary=f"response packet_id={response.packet_id:#02x}) did not match command packet_id={command.packet_id:#02x}",
            command=command,
            response=response,
        )

    @classmethod
    def create_invalid_packet_data(
        cls,
        *,
        command: Command,
        response: Header,
        response_type: type[Response],
        response_data: bytes,
        cause: ValueError | struct.error,
    ):
        return cls(
            summary=f"invalid packet data 0x{response_data.hex()} for {response_type.__name__}: {cause!r}",
            command=command,
            response=response,
        )


@dataclass(kw_only=True, slots=True)
class PhotonNoReplyError(PhotonError):
    """No feeder replied"""


@dataclass(kw_only=True, slots=True)
class PhotonFeederError(PhotonError):
    """Feeder error"""

    @classmethod
    def create_not_ok(cls, *, command: Command, response: Response):
        return cls(
            summary=f"replied {response.status_name}",
            command=command,
            response=response,
        )

    @classmethod
    def create_not_found(cls, *, feeder_address: int):
        return cls(summary="not found", feeder_address=feeder_address)


@dataclass(kw_only=True, slots=True)
class PhotonFeedError(PhotonError):
    """Feed error"""

    result: FeedResult

    @classmethod
    def create_couldnt_reach(cls, *, feeder_address: int, attempts: int):
        return cls(
            summary=f"failed to reach target after {attempts} attempts",
            feeder_address=feeder_address,
            result=FeedResult.COULDNT_REACH,
        )


class FeedResult(enum.StrEnum):
    SUCCESS = enum.auto()
    BUSY = enum.auto()
    TIMEOUT = enum.auto()
    INVALID_LENGTH = enum.auto()
    COULDNT_REACH = enum.auto()
    UNKNOWN_ERROR = enum.auto()

    def __bool__(self):
        return self == FeedResult.SUCCESS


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
