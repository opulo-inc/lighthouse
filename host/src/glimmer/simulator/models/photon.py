# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Photon feeder simulator
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from loglady import Logger

from glimmer.common import logging
from glimmer.common.geometry import Angle, AngleOrDegrees, Vec3
from glimmer.photonio import packets
from glimmer.simulator.models.part_definition import PartDefinition

# All UUIDs for simulated feeders are "FEEDFACE00000000000000XX" where XX is the floor address.
SIMULATED_FEEDER_UUID_PREFIX = [0xFE, 0xED, 0xFA, 0xCE, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]
# Except the one used for simulating feeder floor programming, which has the special
# UUID "0DDBA1100000000000000CA7"
UNPROGRAMMED_FLOOR_FEEDER_UUID = bytes([0x0D, 0xDB, 0xA1, 0x10, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0xA7])


type SpawnPartFn = Callable[[str | PartDefinition, Vec3, Angle], Any]


@dataclass(kw_only=True, repr=False)
class Photon:
    """A model of Photon feeders"""

    _spawn_part: SpawnPartFn | None = field(default=None, repr=False)

    feeders: list[PhotonFeeder] = field(default_factory=list, init=False)

    _log: Logger = field(default_factory=lambda: logging.named("simulator:photon"), init=False, repr=False)
    _floor_programming_feeder: PhotonFeeder | None = field(default=None, init=False)

    def __post_init__(self):
        self.reset(_log=False)

    def reset(self, *, _log: bool = True):
        # Note: there are 51 total feeders in this array, but the zeroth feeder isn't
        # accessible via rs485 since address 0 is reserved by the host. It's easier to
        # just make an array of 51 items than constantly adjust the address. :)
        self.feeders[:] = [PhotonFeeder(_parent=self, addr=n) for n in range(51)]
        self._floor_programming_feeder = None
        if _log:
            self._log.info("all feeders reset")

    def set_all_feeders_present(self, *, present: bool = True):
        for feeder in self.feeders:
            feeder.present = present

    def spawn_part(self, part: str | PartDefinition, xyz: Vec3, rotation: AngleOrDegrees = 0) -> bool:
        if self._spawn_part is None:
            return False
        self._spawn_part(part, xyz, Angle(degrees=rotation))
        return True

    def start_floor_programming(self, *, will_succeed: bool = True):
        """Simulate the process of programming feeder floor addresses.

        In this process, the user is instructed to *remove* all feeders from the machine and then connect a *single*
        feeder to the floor they wish to program.

        This method sets up the simulator to for testing this process:

        - It creates a new feeder with a special UUID at address 0xFF.
        - All incoming commands will be sent to this special feeder and not the normal feeders.
        - Floor programming commands can be used with the special feeder.

        If `will_succeed` is true, the floor programming will work. Otherwise, it'll fail.
        """
        self._floor_programming_feeder = PhotonFeeder(
            _parent=self,
            addr=0xFF,
            uuid=UNPROGRAMMED_FLOOR_FEEDER_UUID,
            program_floor_address_status=will_succeed,
        )

    def stop_floor_programming(self):
        self._floor_programming_feeder = None

    def dispatch_command(self, command: packets.Command) -> packets.Response | None:
        if self._floor_programming_feeder is not None:
            feeders = [self._floor_programming_feeder]
        else:
            feeders = self.feeders

        for feeder in feeders:
            if command.to_addr in (packets.SpecialAddress.BROADCAST, feeder.addr):
                response = feeder.dispatch_command(command)
                if response is not None:
                    return response

        self._log.warning("no feeder handled command", command=command)
        return None

    def dispatch_packet(self, packet: bytes) -> bytes | None:
        command = packets.Command.decode(packet)
        response = self.dispatch_command(command)

        if response is not None:
            return response.pack()

        return None


type LastFeedStatus = Literal["success", "invalid_length", "couldnt_reach", "unknown_error"]


@dataclass(kw_only=True)
class PhotonFeeder:
    _parent: Photon = field(repr=False)

    uuid: bytes = b""
    addr: int
    present: bool = True
    initialized: bool = False
    protocol_version: int = 1
    is_moving: bool = False
    tape_position: int = 0
    last_tape_position: int = 0

    # Together, these are the pose of the feeder. Pick xyz is the place where parts are spawned and can be thought of
    # as the exact position of the exposed tape where parts are picked up on the real feeder. Rotation is similar,
    # feeders on the front rail are at rotation 0, and feeders on the back rail are at rotation 180. Parts spawned
    # are rotated by both the feeder rotation and the part_rotation_in_tape.
    pick_xyz: Vec3 = Vec3()
    rotation: AngleOrDegrees = 0

    part: PartDefinition | str | None = None
    part_rotation_in_tape: AngleOrDegrees = 0
    tape_distance_needed_to_spawn_part: int = 40

    last_feed_status: LastFeedStatus = "success"
    program_floor_address_status: bool = False

    _last_spawn_tape_position: int = field(default=0, init=False)

    _log: Logger = field(init=False)

    def __post_init__(self):
        self._log = logging.named(f"simulator:photon:{self.addr}")

        if not self.uuid:
            self.uuid = bytes([*SIMULATED_FEEDER_UUID_PREFIX, self.addr])

        if self.pick_xyz == Vec3():
            self.pick_xyz = Vec3(50, 100, 5) + Vec3((self.addr - 1) * 15, 0, 0)

    def start_moving(self, distance: int) -> int:
        self.is_moving = True
        self.last_tape_position = self.tape_position
        self.tape_position += distance
        # See PhotonFeeder::calculateExpectedFeedTime
        expected_feed_time_ms = abs((distance * 18) + 30 + (distance * 40) + 200)
        return expected_feed_time_ms

    def finish_moving(self):
        self.is_moving = False
        self.maybe_spawn_part()

    def maybe_spawn_part(self):
        tape_movement = self.tape_position - self._last_spawn_tape_position

        if tape_movement < self.tape_distance_needed_to_spawn_part:
            self._log.debug(
                "tape movement less than distance needed to spawn part",
                tape_movement=tape_movement,
                distance_needed=self.tape_distance_needed_to_spawn_part,
            )

        self._last_spawn_tape_position = self.tape_position
        self.spawn_part()

    def spawned_part_rotation(self) -> Angle:
        return Angle(degrees=self.rotation) + Angle(degrees=self.part_rotation_in_tape)

    def spawn_part(self) -> bool:
        photon = self._parent

        match self.part:
            case None:
                self._log.warn("can not spawn part, none assigned")
                return False
            case str() as part_name:
                pass
            case PartDefinition(name=part_name):
                pass

        rotation = self.spawned_part_rotation()

        spawned = photon.spawn_part(
            self.part,
            self.pick_xyz,
            rotation,
        )

        if spawned:
            self._log.success(
                "spawned",
                part=part_name,
                xyz=self.pick_xyz,
                r=rotation,
            )
        else:
            self._log.error("could not spawn", part=part_name)

        return spawned

    def dispatch_command(self, command: packets.Command) -> packets.Response | None:
        log = self._log.bind(
            packet_id=command.packet_id,
            command_id=packets.CommandID(command.command_id),
        )

        if not self.present:
            log.warning("not responding, not present")
            return None

        def respond(response: packets.Response) -> packets.Response:
            response.to_addr = command.to_addr
            response.from_addr = self.addr
            response.packet_id = command.packet_id
            return response

        match command:
            case packets.GetFeederUUIDCommand():
                log.debug("responding", uuid=self.uuid)
                return respond(
                    packets.GetFeederUUIDResponse(
                        uuid=self.uuid,
                    )
                )

            case packets.GetProtocolVersionCommand():
                log.debug("responding", protocol_version=self.protocol_version)
                return respond(
                    packets.GetProtocolVersionResponse(
                        version=self.protocol_version,
                    )
                )

            case packets.InitializeFeederCommand():
                if self.uuid == command.uuid:
                    self.initialized = True
                    status = packets.ResponseStatus.OK
                    log.success("initialized", uuid=self.uuid)
                else:
                    status = packets.ResponseStatus.WRONG_FEEDER_ID
                    log.warning(
                        "attempted to initialize feeder with incorrect uuid", expected=self.uuid, actual=command.uuid
                    )

                return respond(packets.InitializeFeederResponse(status=status, uuid=self.uuid))

            case packets.IdentifyFeederCommand() | packets.GetFeederAddressCommand():
                if self.uuid != command.uuid:
                    log.debug("uuid does not match, not responding", expected=self.uuid, actual=command.uuid)
                    return None

                log.debug("uuid found, responding", uuid=self.uuid)
                return respond(packets.Response())

            case packets.MoveForwardCommand() | packets.MoveBackwardCommand():
                if not self.initialized:
                    log.warning("can not move feeder, uninitialized")
                    # NOTE: Photon firmware currently returns an InitializeFeederResponse instead of a MoveResponse.
                    return respond(
                        packets.InitializeFeederResponse(
                            status=packets.ResponseStatus.UNINITIALIZED_FEEDER,
                            uuid=self.uuid,
                        )
                    )

                # Note: the Photon feeder firmware doesn't currently handle this case in the same way. It *should*,
                # it just doesn't.
                if self.is_moving:
                    log.warning("can not move feeder, feed in progress")
                    return respond(
                        packets.MoveResponse(
                            status=packets.ResponseStatus.FEEDING_IN_PROGRESS,
                        )
                    )

                distance = command.distance if isinstance(command, packets.MoveForwardCommand) else -command.distance

                if distance == 0:
                    log.warning("feed with zero distance?")

                expected_time = self.start_moving(distance)

                log.success("feeding", distance=distance, expected_time=expected_time)
                return respond(packets.MoveResponse(expected_time=expected_time))

            case packets.MoveStatusCommand():
                self.finish_moving()

                match self.last_feed_status:
                    case "success":
                        status = packets.ResponseStatus.OK
                    case "invalid_length" | "couldnt_reach":
                        status = packets.ResponseStatus.COULDNT_REACH
                    case "unknown_error":
                        status = packets.ResponseStatus.UNKNOWN

                self._log.debug("responding", status=packets.ResponseStatus(status).name)
                return respond(packets.Response(status=status))

            case packets.FindUninitializedFeedersCommand():
                if self.initialized:
                    log.debug("initialized, not responding")
                    return None

                log.debug("uninitialized, responding", uuid=self.uuid)
                return respond(packets.GetFeederUUIDResponse(uuid=self.uuid))

            case packets.ProgramFeederFloorAddressCommand():
                # NOTE: Photon firmware doesn't currently double-check the UUID here.
                if self.uuid != command.uuid:
                    log.warning("uuid mismatch", expected=self.uuid, actual=command.uuid)
                    return respond(packets.Response(status=packets.ResponseStatus.WRONG_FEEDER_ID))

                # NOTE: This only succeeds if the current address is 0xFF, which matches the behavior for the photon
                # firmware, as address 0xFF is used when the feeder floor doesn't have a programmed address.
                if self.addr != packets.SpecialAddress.BROADCAST:
                    log.warning("address mismatch", expected=packets.SpecialAddress.BROADCAST, actual=self.addr)
                    return respond(packets.Response(status=packets.ResponseStatus.FAIL))

                self.addr = command.addr
                log.success("set feeder address", addr=self.addr, uuid=self.uuid)
                return respond(packets.Response())

            case _:
                log.warning("unhandled command")
                return None
