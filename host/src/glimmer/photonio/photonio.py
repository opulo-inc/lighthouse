# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation of the Photon feeder protocol via RS485.

References:
- https://github.com/photonfirmware/photon/blob/08e6dde0df4faec6911b31d620de31bf39a99e0d/photon/src/PhotonFeederProtocol.cpp
"""

import struct
import time
from collections.abc import Mapping

import pydantic

from glimmer.common import logging
from glimmer.common.simple_observable_state import SimpleObservableState
from glimmer.common.timeout import Timeout
from glimmer.machineio.rs485io import IRS485IO, RS485Error, RS485ReadError, RS485TimeoutError

from . import packets
from .types import (
    FeederState,
    FeedResult,
    PhotonError,
    PhotonFeederError,
    PhotonFeedError,
    PhotonNoReplyError,
    PhotonProtocolError,
)


class PhotonIOState(pydantic.BaseModel):
    feeders: dict[str, FeederState] = pydantic.Field(
        default_factory=lambda: {str(k): FeederState(address=k) for k in range(1, 51)}
    )


class PhotonIO:
    """Handles communication with Photon feeders over RS-485"""

    def __init__(self, rs485io: IRS485IO):
        super().__init__()
        self.io = rs485io

        self.state, self._set_state, self._update_state, self.on_state_changed = SimpleObservableState.create(
            PhotonIOState()
        )

        self._packet_id = 0
        self._log = logging.bind(prefix="photon")

    def _get_feeder(self, addr: int | str):
        return self.state().feeders[str(addr)]

    def _update_feeder(self, addr: int | str, feeder):
        feeders = self.state().feeders
        feeders[str(addr)] = feeder
        self._update_state(feeders=feeders)

    def send[T: packets.Response](self, command: packets.Command, response_type: type[T]) -> T:
        command.packet_id = self._packet_id
        self._packet_id = (self._packet_id + 1) & 0xFF

        request_data = command.pack()

        try:
            result = self.io.transaction(request=request_data)
        except RS485TimeoutError as err:
            raise PhotonNoReplyError(*err.args) from err
        except RS485ReadError as err:
            raise PhotonProtocolError(*err.args) from err
        except RS485Error as err:
            raise PhotonProtocolError(*err.args) from err

        if len(result.errors) > 1:
            self._log.warning("response with valid packet also contained errors", result=result)

        if len(result.responses) > 1:
            self._log.warning(
                "multiple packets found, expected only one. only using the most recent one", result=result
            )

        response_data = result.responses[-1]

        try:
            header = packets.Response.unpack(response_data, strict_len=False)
        except (ValueError, struct.error) as err:
            msg = f"Invalid packet header data {response_data.hex()}"
            raise PhotonProtocolError(msg) from err

        if header.status != packets.ResponseStatus.OK:
            msg = f"Feeder at {command.to_addr} replied with {packets.ResponseStatus(header.status).name}"
            raise PhotonFeederError(msg)

        try:
            response = response_type.unpack(response_data)
        except (ValueError, struct.error) as err:
            msg = f"Invalid packet data {response_data.hex()} for {response_type.__name__}"
            raise PhotonProtocolError(msg) from err

        if response.packet_id != command.packet_id:
            msg = f"Expected packet id 0x{command.packet_id:02x}, got 0x{response.packet_id:02x}"
            raise PhotonProtocolError(msg)

        if response.status != packets.ResponseStatus.OK:
            msg = f"Feeder at {command.to_addr} replied with {packets.ResponseStatus(response.status).name}"
            raise PhotonFeederError(msg)

        return response

    def get_uuid(self, addr: int) -> str | None:
        feeder = self._get_feeder(addr)

        try:
            resp = self.send(
                packets.GetFeederUUIDCommand(
                    from_addr=packets.SpecialAddress.HOST,
                    to_addr=addr,
                ),
                packets.GetFeederUUIDResponse,
            )
        except PhotonNoReplyError:
            self._log.info(f"no feeder at 0x{addr:02x}")
            feeder.present = False
            feeder.uuid = None
            self._update_feeder(addr, feeder)
            return None

        uuid = resp.uuid.hex()
        self._log.info(f"feeder at 0x{addr:02x} is {uuid}")

        feeder.present = True
        feeder.uuid = uuid
        self._update_feeder(addr, feeder)

        return uuid

    def scan(self, start: int = 1, end: int = 50) -> Mapping[int, str]:
        found = {}

        for addr in range(start, end + 1):
            uuid = self.get_uuid(addr)

            if uuid:
                found[addr] = uuid

        return found

    def get_protocol_version(self, addr: int) -> int | None:
        try:
            resp = self.send(
                packets.GetProtocolVersionCommand(
                    from_addr=packets.SpecialAddress.HOST,
                    to_addr=addr,
                ),
                packets.GetProtocolVersionResponse,
            )
        except PhotonNoReplyError:
            self._log.info(f"no feeder at 0x{addr:02x}")
            return None

        feeder = self._get_feeder(addr)
        feeder.protocol_version = resp.version
        self._update_feeder(addr, feeder)

        return resp.version

    def initialize(self, addr: int, uuid: str | None = None):
        if uuid is None:
            uuid = self.get_uuid(addr)

        if not uuid:
            msg = f"feeder at 0x{addr:02x} could not be initialized, could not get feeder uuid (is it connected?)"
            raise PhotonFeederError

        resp = self.send(
            packets.InitializeFeederCommand(
                from_addr=packets.SpecialAddress.HOST,
                to_addr=addr,
                uuid=bytes.fromhex(uuid),
            ),
            packets.InitializeFeederResponse,
        )

        if resp.status != packets.ResponseStatus.OK:
            msg = f"feeder at 0x{addr:02x} could not be initialized: {resp.status.name}"
            raise PhotonFeederError(msg)

        feeder = self._get_feeder(addr)
        feeder.initialized = True
        self._update_feeder(addr, feeder)

    def identify(self, uuid: str):
        _ = self.send(
            packets.IdentifyFeederCommand(
                from_addr=packets.SpecialAddress.HOST,
                to_addr=packets.SpecialAddress.BROADCAST,
                uuid=bytes.fromhex(uuid),
            ),
            packets.Response,
        )

    def get_address(self, uuid: str) -> int | None:
        try:
            resp = self.send(
                packets.GetFeederAddressCommand(
                    from_addr=packets.SpecialAddress.HOST,
                    to_addr=packets.SpecialAddress.BROADCAST,
                    uuid=bytes.fromhex(uuid),
                ),
                packets.Response,
            )
        except PhotonNoReplyError:
            self._log.info(f"no feeder with uuid {uuid}")
            return None

        addr = resp.from_addr

        self._log.info(f"feeder {uuid} is at 0x{addr:02x}")

        feeder = self._get_feeder(addr)
        feeder.reset()
        feeder.present = True
        feeder.uuid = uuid
        self._update_feeder(addr, feeder)

        return resp.from_addr

    def find_uninitialized(self) -> str | None:
        try:
            resp = self.send(
                packets.FindUninitializedFeedersCommand(
                    from_addr=packets.SpecialAddress.HOST,
                    to_addr=packets.SpecialAddress.BROADCAST,
                ),
                packets.GetFeederUUIDResponse,
            )
        except PhotonNoReplyError:
            return None

        return resp.uuid.hex()

    def program_floor_address(self, uuid: str, addr: int) -> None:
        _ = self.send(
            packets.ProgramFeederFloorAddressCommand(
                from_addr=packets.SpecialAddress.HOST,
                to_addr=packets.SpecialAddress.BROADCAST,
                uuid=bytes.fromhex(uuid),
                addr=addr,
            ),
            packets.Response,
        )

        feeder = self._get_feeder(addr)
        feeder.reset()
        feeder.present = True
        feeder.uuid = uuid
        self._update_feeder(addr, feeder)

        self._log.success("programmed feeder floor 0x{addr:02x} from feeder {uuid}")

    def feed(
        self,
        addr: int,
        distance_tenths_mm: int,
        feed_attempts: int = 3,
        feed_retry_interval: float = 0.5,
        check_interval: float = 0.2,
        min_timeout: float = 1,
        grace_duration: float = 5,
    ) -> FeedResult:
        time_to_feed_ms = self.start_feed_with_retries(
            addr=addr,
            distance_tenths_mm=distance_tenths_mm,
            attempts=feed_attempts,
            retry_interval=feed_retry_interval,
        )
        time_to_feed_s = time_to_feed_ms / 1000
        time_to_feed_s = min(min_timeout, time_to_feed_s)

        t = Timeout(duration=time_to_feed_s + grace_duration)
        self._log.info("checking feed status", addr=addr, timeout=t.duration)

        while not t.expired:
            result = self.get_feed_result(addr)

            if result != FeedResult.busy:
                return result

            t.sleep(check_interval)

        self._log.warning("feeder did not reply with feed status before timeout", addr=addr, timeout=t.duration)

        return FeedResult.timeout

    def start_feed_with_retries(
        self, addr: int, distance_tenths_mm: int, attempts: int = 3, retry_interval: float = 0.5
    ) -> int:
        for n in range(attempts):
            try:
                return self.start_feed(addr=addr, distance_tenths_mm=distance_tenths_mm)
            except PhotonError as err:
                self._log.warning(f"feeder failed to feed, attempt {n + 1}/{attempts}", err=err)
                if n == attempts - 1:
                    raise
                time.sleep(retry_interval)
        msg = f"failed to feed after {attempts} attempts"
        raise PhotonFeedError(FeedResult.couldnt_reach, msg)

    def start_feed(self, addr: int, distance_tenths_mm: int) -> int:
        pkt = packets.MoveForwardCommand
        if distance_tenths_mm < 0:
            pkt = packets.MoveBackwardCommand

        resp = self.send(
            pkt(
                from_addr=packets.SpecialAddress.HOST,
                to_addr=addr,
                distance=abs(distance_tenths_mm),
            ),
            packets.MoveResponse,
        )

        feeder = self._get_feeder(addr)
        feeder.feeding = True
        feeder.distance_fed += distance_tenths_mm
        self._update_feeder(addr, feeder)

        return resp.expected_time

    def get_feed_result(self, addr: int) -> FeedResult:
        result = FeedResult.busy

        try:
            response = self.send(
                packets.MoveStatusCommand(
                    from_addr=packets.SpecialAddress.HOST,
                    to_addr=addr,
                ),
                packets.Response,
            )
            result = _response_status_to_feed_status(response.status)

        # NOTE: The photon feeders do *not* respond when busy, so treat a timeout as an indication that the feeder is
        # still feeding and too busy to reply.
        except PhotonNoReplyError:
            result = FeedResult.busy

        finally:
            feeder = self._get_feeder(addr)
            feeder.feeding = False
            self._update_feeder(addr, feeder)

        return result


def _response_status_to_feed_status(response_status: packets.ResponseStatus):
    match response_status:
        case packets.ResponseStatus.OK:
            return FeedResult.success
        case packets.ResponseStatus.COULDNT_REACH:
            return FeedResult.couldnt_reach
        case packets.ResponseStatus.FEEDING_IN_PROGRESS:
            return FeedResult.busy
        case _:
            return FeedResult.unknown_error
