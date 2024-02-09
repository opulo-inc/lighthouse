# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Callable

from . import packets


class Photon:
    """Handles communication with Photon feeders"""

    def __init__(self, io: Callable[[bytes], bytes]):
        self.io = io
        self._packet_id = 0

    def send[T: packets.Response](self, command: packets.Command, response_type: type[T]) -> T:
        command.packet_id = self._packet_id
        self._packet_id = (self._packet_id + 1) & 0xFF

        request_data = command.pack()
        response_data = self.io(request_data)
        response = response_type.unpack(response_data)

        if response.packet_id != command.packet_id:
            msg = f"Expected packet id {command.packet_id:02x}, got {response.packet_id:02x}"
            raise ValueError(msg)

        return response

    def get_feeder_uuid(self, addr: int):
        resp = self.send(
            packets.GetFeederUUIDCommand(
                from_addr=0,
                to_addr=addr,
            ),
            packets.GetFeederUUIDResponse,
        )
        return resp.uuid.hex()

    def scan(self):
        for addr in range(1, 51):
            self.get_feeder_uuid(addr)


if __name__ == "__main__":

    def mock_io(request_data: bytes) -> bytes:
        return bytes.fromhex("0001000DE3000026800B5055530420383037")

    p = Photon(io=mock_io)

    print(p.get_feeder_uuid(1))
    print(p.get_feeder_uuid(2))
