# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Photon feeder simulator
"""

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common import logging
from glimmer.photonio import packets

# All UUIDs for simulated feeders are "FEEDFACE00000000000000XX" where XX is the floor address.
SIMULATED_FEEDER_UUID_PREFIX = [0xFE, 0xED, 0xFA, 0xCE, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]
# Except the one used for simulating feeder floor programming, which has the special
# UUID "0DDBA1100000000000000CA7"
UNPROGRAMMED_FLOOR_FEEDER_UUID = bytes([0x0D, 0xDB, 0xA1, 0x10, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0xA7])


class Photon:
    """A model of Photon feeders"""

    feeders: list[PhotonFeeder]
    allow_floor_programming: bool

    def __init__(self):
        super().__init__()
        self._log = logging.bind(prefix="photon")
        self.allow_floor_programming = False
        self.feeders = []
        self.reset()

    def reset(self):
        # Note: there are 51 total feeders in this array, but the zeroth feeder isn't
        # accessible via rs485 since address 0 is reserved by the host. It's easier to
        # just make an array of 51 items than constantly adjust the address. :)
        self.feeders[:] = [PhotonFeeder(n) for n in range(51)]

    def remove_feeder(self, addr: int):
        self.feeders[addr].present = False

    def remove_all_feeders(self):
        for feeder in self.feeders:
            feeder.present = False

    def add_feeder(self, addr: int):
        self.feeders[addr].present = True

    def add_all_feeders(self):
        for feeder in self.feeders:
            feeder.present = True

    def start_floor_programming(self):
        # Simulate the process of programming feeder floor addresses. In this
        # process, the user is instructed to *remove* all feeders from the
        # machine and then connect a *single* feeder to the floor they wish
        # to program.
        #
        # For the simulator, it just removes all the feeders and sets an
        # internal flag that lets dispatch() reply to the broadcast for
        # uninitialized feeders.
        #
        # This can be called using the START_FEEDER_FLOOR_PROGRAMMING extended
        # command.
        self.reset()

        for feeder in self.feeders:
            feeder.present = False

        self.allow_floor_programming = True

    def stop_floor_programming(self):
        self.allow_floor_programming = False

    def dispatch(self, packet: bytes) -> bytes | None:
        command = packets.Command.decode(packet)

        resp = None

        match command:
            case packets.GetFeederUUIDCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None

                resp = packets.GetFeederUUIDResponse(
                    uuid=feeder.uuid,
                )

            case packets.GetProtocolVersionCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None

                resp = packets.GetProtocolVersionResponse(
                    version=feeder.protocol_version,
                )

            case packets.InitializeFeederCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None
                if command.uuid != feeder.uuid:
                    self._log.warning(f"uuid mismatch for feeder at {command.to_addr}")
                    return None

                feeder.initialized = True

                resp = packets.InitializeFeederResponse(
                    uuid=command.uuid,
                )

                self._log.success(f"initialized feeder at {command.to_addr}")

            case packets.IdentifyFeederCommand() | packets.GetFeederAddressCommand():
                addr = command.uuid[-1]
                feeder = self.feeders[addr]
                if not feeder.present:
                    self._log.info(f"no feeder with uuid {command.uuid.hex()}")
                    return None

                resp = packets.Response(
                    from_addr=addr,
                )

            case packets.MoveFowardCommand() | packets.MoveBackwardCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None

                if not feeder.initialized:
                    self._log.warning(f"feeder {command.to_addr} is not initialized, can't feed")
                    resp = packets.MoveResponse(status=packets.ResponseStatus.UNINITIALIZED_FEEDER)

                elif feeder.feeding:
                    # Note: the feeder firmware doesn't currently behave this way.
                    self._log.warning(f"feeder {command.to_addr} is still feeding")
                    resp = packets.MoveResponse(status=packets.ResponseStatus.FEEDING_IN_PROGRESS)

                else:
                    feeder.feeding = True
                    if isinstance(command, packets.MoveFowardCommand):
                        feeder.distance_fed += command.distance
                    else:
                        feeder.distance_fed -= command.distance

                    resp = packets.MoveResponse(
                        expected_time=64,
                    )

                    self._log.success(
                        f"moved feeder {command.to_addr} {command.distance} units to {feeder.distance_fed}"
                    )

            case packets.MoveStatusCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None

                feeder.feeding = False
                resp = packets.Response(status=packets.ResponseStatus.OK)

            case packets.FindUninitializedFeedersCommand():
                if not self.allow_floor_programming:
                    self._log.error(
                        "tried to find programming feeder, but START_FEEDER_FLOOR_PROGRAMMING has not been sent!"
                    )
                    return None

                resp = packets.GetFeederUUIDResponse(
                    status=packets.ResponseStatus.OK,
                    uuid=UNPROGRAMMED_FLOOR_FEEDER_UUID,
                )

            case packets.ProgramFeederFloorAddressCommand():
                if command.uuid != UNPROGRAMMED_FLOOR_FEEDER_UUID:
                    self._log.error(
                        f"attempted to program the floor with feeder {command.uuid.hex()}, which isn't special feeder uuid!"
                    )
                    resp = packets.Response(status=packets.ResponseStatus.WRONG_FEEDER_ID)

                elif not self.allow_floor_programming:
                    self._log.error("attempted to program floor, but START_FEEDER_FLOOR_PROGRAMMING has not been sent!")
                    resp = packets.Response(status=packets.ResponseStatus.FAIL)

                else:
                    feeder = self.feeders[command.addr]

                    feeder.uuid = command.uuid
                    feeder.present = True

                    self._log.success(f"programmed feeder floor address as {command.addr}")

                    resp = packets.Response(
                        from_addr=command.addr,
                    )

            case _:
                pass

        if resp is not None:
            resp.from_addr = resp.from_addr if resp.from_addr else command.to_addr
            resp.to_addr = command.from_addr
            resp.packet_id = command.packet_id
            resp.status = resp.status if resp.status else packets.ResponseStatus.OK
            return resp.pack()

        return None


@dataclass
class PhotonFeeder:
    addr: int
    present: bool = True
    initialized: bool = False
    protocol_version: int = 1
    feeding: bool = False
    distance_fed: int = 0
    _uuid = None

    @property
    def uuid(self) -> bytes:
        if self._uuid is not None:
            return self._uuid
        return bytes([*SIMULATED_FEEDER_UUID_PREFIX, self.addr])

    @uuid.setter
    def uuid(self, val: bytes):
        self._uuid = val
