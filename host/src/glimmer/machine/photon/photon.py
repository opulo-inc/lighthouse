# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation of the Photon feeder protocol via RS485.

References:
- https://github.com/photonfirmware/photon/blob/08e6dde0df4faec6911b31d620de31bf39a99e0d/photon/src/PhotonFeederProtocol.cpp
"""

import struct
from collections.abc import Mapping

from glimmer.base import logging
from glimmer.machine import rs485

from . import packets


class PhotonError(RuntimeError):
    pass


class PhotonProtocolError(PhotonError):
    """An error from the protocol-level, typically not recoverable"""


class PhotonNoReplyError(PhotonError):
    """No feeder replied to the command"""


class PhotonFeederError(PhotonError):
    """There's an issue with a specific feeder"""


class Photon:
    """Handles communication with Photon feeders over RS-485"""

    def __init__(self, io: rs485.AbstractRS485):
        super().__init__()
        self.io = io
        self._packet_id = 0
        self._log = logging.bind(prefix="photon")

    def send[T: packets.Response](self, command: packets.Command, response_type: type[T]) -> T:
        command.packet_id = self._packet_id
        self._packet_id = (self._packet_id + 1) & 0xFF

        request_data = command.pack()

        try:
            response_data = self.io.transaction(packet=request_data)
        except rs485.RS485TimeoutError as err:
            raise PhotonNoReplyError(*err.args) from err
        except rs485.RS485ReadError as err:
            raise PhotonProtocolError(*err.args) from err
        except rs485.RS485Error as err:
            raise PhotonProtocolError(*err.args) from err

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
        try:
            resp = self.send(
                packets.GetFeederUUIDCommand(
                    from_addr=0,
                    to_addr=addr,
                ),
                packets.GetFeederUUIDResponse,
            )
        except PhotonNoReplyError:
            self._log.info(f"no feeder at 0x{addr:02x}")
            return None

        uuid = resp.uuid.hex()
        self._log.info(f"feeder at 0x{addr:02x} is {uuid}")
        return uuid

    def scan(self, start=1, end=50) -> Mapping[int, str]:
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
                    from_addr=0,
                    to_addr=addr,
                ),
                packets.GetProtocolVersionResponse,
            )
        except PhotonNoReplyError:
            self._log.info(f"no feeder at 0x{addr:02x}")
            return None

        return resp.version

    def initialize(self, addr: int, uuid: str):
        resp = self.send(
            packets.InitializeFeederCommand(
                from_addr=0,
                to_addr=addr,
                uuid=bytes.fromhex(uuid),
            ),
            packets.InitializeFeederResponse,
        )

        if resp.status != packets.ResponseStatus.OK:
            msg = f"feeder at 0x{addr:02x} could not be initialized: {resp.status.name}"
            raise PhotonFeederError(msg)

    def identify(self, uuid: str):
        _ = self.send(
            packets.IdentifyFeederCommand(
                from_addr=0,
                to_addr=0xFF,
                uuid=bytes.fromhex(uuid),
            ),
            packets.Response,
        )

    def get_address(self, uuid: str) -> int | None:
        try:
            resp = self.send(
                packets.GetFeederAddressCommand(
                    from_addr=0,
                    to_addr=0xFF,
                    uuid=bytes.fromhex(uuid),
                ),
                packets.Response,
            )
        except PhotonNoReplyError:
            self._log.info(f"no feeder with uuid {uuid}")
            return None

        self._log.info(f"feeder {uuid} is at 0x{resp.from_addr:02x}")
        return resp.from_addr

    def find_uninitialized(self) -> int | None:
        try:
            resp = self.send(
                packets.FindUninitializedFeedersCommand(
                    from_addr=0,
                    to_addr=0xFF,
                ),
                packets.Response,
            )
        except PhotonNoReplyError:
            return None

        return resp.from_addr

    def program_floor_address(self, uuid: str, addr: int):
        _ = self.send(
            packets.ProgramFeederFloorAddressCommand(
                from_addr=0,
                to_addr=0xFF,
                uuid=bytes.fromhex(uuid),
                addr=addr,
            ),
            packets.Response,
        )
        self._log.success("programmed feeder floor 0x{addr:02x} from feeder {uuid}")

    def feed(self, addr: int, distance: int) -> int:
        pkt = packets.MoveFowardCommand
        if distance < 0:
            pkt = packets.MoveBackwardCommand
            distance = abs(distance)

        resp = self.send(
            pkt(
                from_addr=0,
                to_addr=addr,
                distance=distance,
            ),
            packets.MoveResponse,
        )

        return resp.expected_time

    def feed_status(self, addr: int) -> bool:
        try:
            _ = self.send(
                packets.MoveStatusCommand(
                    from_addr=0,
                    to_addr=addr,
                ),
                packets.Response,
            )
        except PhotonFeederError:
            return False

        return True
