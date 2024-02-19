# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from vignettes.control.machine import rs485

from . import packets


class Photon:
    """Handles communication with Photon feeders"""

    def __init__(self, io: rs485.RS485):
        self.io = io
        self._packet_id = 0

    def send[T: packets.Response](self, command: packets.Command, response_type: type[T]) -> T | None:
        command.packet_id = self._packet_id
        self._packet_id = (self._packet_id + 1) & 0xFF

        request_data = command.pack()
        response_data = self.io.transaction(packet=request_data)

        if response_data is None:
            if response_type is None:
                return None

            msg = f"No response received for packet 0x{command.packet_id:02x}"
            raise ValueError(msg)

        response = response_type.unpack(response_data)

        if response.packet_id != command.packet_id:
            msg = f"Expected packet id 0x{command.packet_id:02x}, got 0x{response.packet_id:02x}"
            raise ValueError(msg)

        return response

    def get_uuid(self, addr: int) -> str | None:
        resp = self.send(
            packets.GetFeederUUIDCommand(
                from_addr=0,
                to_addr=addr,
            ),
            packets.GetFeederUUIDResponse,
        )

        if resp is None:
            return None

        return resp.uuid.hex()

    def scan(self, start=1, end=50):
        found = {}

        for addr in range(start, end + 1):
            uuid = self.get_uuid(addr)

            if uuid:
                found[addr] = uuid

        return found

    def get_protocol_version(self, addr: int) -> int | None:
        resp = self.send(
            packets.GetProtocolVersionCommand(
                from_addr=0,
                to_addr=addr,
            ),
            packets.GetProtocolVersionResponse,
        )

        if resp is None:
            return None

        return resp.version

    def initialize(self, addr: int, uuid: str) -> bool:
        resp = self.send(
            packets.InitializeFeederCommand(
                from_addr=0,
                to_addr=addr,
                uuid=bytes.fromhex(uuid),
            ),
            packets.InitializeFeederResponse,
        )

        # TODO: Handle errors

        return resp is not None and resp.status == packets.ResponseStatus.OK

    def identify(self, uuid: str) -> bool:
        resp = self.send(
            packets.IdentifyFeederCommand(
                from_addr=0,
                to_addr=0xFF,
                uuid=bytes.fromhex(uuid),
            ),
            packets.Response,
        )

        return resp is not None

    def get_address(self, uuid: str) -> int | None:
        resp = self.send(
            packets.GetFeederAddressCommand(
                from_addr=0,
                to_addr=0xFF,
                uuid=bytes.fromhex(uuid),
            ),
            packets.Response,
        )

        if resp is None:
            return None

        return resp.from_addr

    def find_uninitialized(self) -> int | None:
        resp = self.send(
            packets.FindUninitializedFeedersCommand(
                from_addr=0,
                to_addr=0xFF,
            ),
            packets.Response,
        )

        if resp is None:
            return None

        return resp.from_addr

    def program_floor_address(self, uuid: bytes, addr: int) -> bool:
        resp = self.send(
            packets.ProgramFeederFloorAddressCommand(
                from_addr=0,
                to_addr=0xFF,
                uuid=bytes.fromhex(uuid),
                addr=addr,
            ),
            packets.Response,
        )

        if resp is None:
            return False

        return True

    def feed(self, addr: int, distance: int) -> int | None:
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

        # TODO: Handle errors
        # TODO: This currently always times out, maybe I need to update my
        # firmware?

        if resp is None:
            return None

        return resp.expected_time

    def feed_status(self, addr: int):
        resp = self.send(
            packets.MoveStatusCommand(
                from_addr=0,
                to_addr=addr,
            ),
            packets.Response,
        )

        if not resp:
            return None

        return resp.status
