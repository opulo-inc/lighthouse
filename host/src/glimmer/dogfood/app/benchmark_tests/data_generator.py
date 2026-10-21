# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import random

import glimmer.dogfood.app.feeders as feederspkg
import glimmer.dogfood.app.flight as flightpkg
import glimmer.dogfood.app.job as jobpkg
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Err, Ok
from glimmer.pnp.board_pose import BoardPose

from . import name_generator

SEED = 4
RNG = random.Random(SEED)


def uniform_round(a: float, b: float, decimals: int = 2) -> float:
    return round(RNG.uniform(a, b), decimals)


def create_vec3():
    return Vec3(
        uniform_round(0, 500.0),
        uniform_round(0, 500.0),
        uniform_round(0.0, 50.0),
    )


def create_angle():
    return Angle(degrees=uniform_round(0.0, 360.0, decimals=1))


def create_timespan():
    return flightpkg.model.Timespan(
        start_ms=RNG.randint(1_000_000, 10_000_000),
        end_ms=RNG.randint(10_000_000, 100_000_000),
    )


def create_job(
    num_parts: int = 100,
    num_feeders: int = 200,
    num_boards: int = 5,
    num_fiducials_per_board: int = 10,
    num_placements_per_board: int = 100,
) -> jobpkg.Job:
    # Note that names and such are chosen specifically to avoid triggering any caching or deduplication logic in the
    # serialization code, so this should be a worst-case scenario for serialization performance.

    names = name_generator.generate("-")

    job = jobpkg.Job()

    for _ in range(num_parts):
        name = next(names)
        jobpkg.Part(
            job=job,
            name=name,
            thickness=uniform_round(0.2, 5.0),
            size=Vec2(
                uniform_round(0.2, 10.0),
                uniform_round(0.2, 10.0),
            ),
            nozzle=RNG.choice(("left", "right")),
            light_sensitivity=uniform_round(0.0, 1.0),
            rotation_in_tape=Angle(degrees=uniform_round(0.0, 360.0, decimals=1)),
        )

    part_names = list(job.parts)

    for n in range(num_feeders):
        name = next(names)
        jobpkg.PhotonFeeder(
            job=job,
            name=name,
            part=RNG.choice(part_names),
            position=Vec3(
                uniform_round(0, 500.0),
                uniform_round(0, 500.0),
                uniform_round(0.0, 50.0),
            ),
            feed_distance_mm=RNG.choice((0, 4, 8, 12, 16)),
            photon_address=n,
        )

    for _ in range(num_boards):
        board = jobpkg.Board(
            job=job,
            name=next(names),
            pose=BoardPose.create_from_position_and_rotation(
                position=Vec2(
                    uniform_round(0, 500.0),
                    uniform_round(0, 500.0),
                ),
                rotation=Angle(degrees=uniform_round(0.0, 360.0, decimals=1)),
            ),
        )

        for n in range(num_fiducials_per_board):
            jobpkg.Fiducial(
                board=board,
                name=f"FID{n}",
                position=Vec2(
                    uniform_round(0.0, 100.0),
                    uniform_round(0.0, 100.0),
                ),
                light_sensitivity=uniform_round(0.0, 1.0),
                diameter=uniform_round(0.5, 10.0),
            )

        for n in range(num_placements_per_board):
            jobpkg.Placement(
                board=board,
                name=f"{RNG.choice('CRUQLDY')}{n}",
                part=RNG.choice(part_names),
                position=Vec2(
                    uniform_round(0.0, 100.0),
                    uniform_round(0.0, 100.0),
                ),
                rotation=Angle(degrees=uniform_round(0.0, 360.0, decimals=1)),
                value=next(names),
                package=next(names),
            )

    return job


def create_feed_result(part_names: list[str], feeder_names: list[str]):
    return RNG.choice(
        (
            None,
            Ok(
                feederspkg.FeedInfo(
                    feeder_type=RNG.choice(("photon", "dogtreat", "strip")),
                    feeder_name=RNG.choice(feeder_names),
                    part=RNG.choice(part_names),
                    pick_position=create_vec3(),
                    nozzle=RNG.choice(("left", "right")),
                    initial_rotation=create_angle(),
                )
            ),
            Err(
                flightpkg.model.FeedError(
                    message=f"feed failed: {RNG.choice(part_names)} {RNG.choice(feeder_names)}",
                    reason=RNG.choice(list(flightpkg.model.FeedFailedReason)),
                    error=Exception(f"simulated feed error: {RNG.choice(part_names)} {RNG.choice(feeder_names)}"),
                )
            ),
        )
    )


def create_pick_result(part_names: list[str], feeder_names: list[str]):
    return RNG.choice(
        (
            None,
            Ok(
                flightpkg.model.PickedPart(
                    by=RNG.choice(list(flightpkg.model.PickedBy)),
                    position=create_vec3(),
                )
            ),
            Err(
                flightpkg.model.PickError(
                    message=f"pick failed: {RNG.choice(part_names)} {RNG.choice(feeder_names)}",
                    reason=RNG.choice(list(flightpkg.model.PickFailedReason)),
                    error=Exception(f"simulated pick error: {RNG.choice(part_names)} {RNG.choice(feeder_names)}"),
                )
            ),
        )
    )


def create_target_part_pose():
    return flightpkg.TargetPartPose(
        nozzle=RNG.choice(("left", "right")),
        part_thickness=uniform_round(0.2, 5.0),
        destination_rotation=create_angle(),
        initial_rotation=create_angle(),
    )


def create_machine_align_result(placement: flightpkg.model.Placement):
    pose = flightpkg.model.PartPose(
        target=create_target_part_pose(),
        reference_position=create_vec3(),
        head_position=create_vec3().xy,
        nozzle_position=create_vec3(),
        nozzle_rotation=create_angle(),
    )

    return RNG.choice(
        (
            None,
            Ok(
                flightpkg.model.MachineAlignedPart(
                    pose=pose,
                    detection_options=flightpkg.model.DetectionOptions(
                        size=create_vec3().xy, light_sensitivity=uniform_round(0.0, 1.0)
                    ),
                )
            ),
            Err(
                flightpkg.model.MachineAlignError(
                    pose=pose,
                    message=f"align failed for {placement.name}",
                    error=Exception(f"simulated align error for {placement.name}"),
                )
            ),
        )
    )


def create_operator_align_result():
    pose = flightpkg.model.PartPose(
        target=create_target_part_pose(),
        reference_position=create_vec3(),
        head_position=create_vec3().xy,
        nozzle_position=create_vec3(),
        nozzle_rotation=create_angle(),
    )
    return RNG.choice(
        (
            None,
            Ok(flightpkg.model.OperatorAlignedPart(pose=pose)),
            Err(flightpkg.model.OperatorAlignError()),
        )
    )


def create_flight(job: jobpkg.Job) -> flightpkg.model.Flight:
    flight = flightpkg.model.Flight(job=job)

    feeder_names = list(job.feeders)
    part_names = list(job.parts)

    for board in flight.boards.values():
        for placement in board.placements.values():
            # Populate the flight with some dummy data, just to make sure the serialization has to deal with it.
            # We're kind of ignoring domain logic here, so this data isn't supposed to make sense, just take up space.
            placement.state = RNG.choice(list(flightpkg.model.PlacementState))
            placement.outcome = RNG.choice(list(flightpkg.model.PlacementOutcome))
            placement.timespan = create_timespan()
            placement.takeover_state = RNG.choice([None, *flightpkg.model.TakeoverState])
            placement.takeover_reason = RNG.choice([None, *flightpkg.model.TakeoverState])
            placement.feed_count = RNG.randint(0, 100)
            placement.feeder_name = RNG.choice([None, *feeder_names])
            placement.machine_feed_result = create_feed_result(part_names, feeder_names)
            placement.operator_feed_result = create_feed_result(part_names, feeder_names)
            placement.feed_timespan = RNG.choice((None, create_timespan()))
            placement.pick_count = RNG.randint(0, 10)
            placement.machine_pick_result = create_pick_result(part_names, feeder_names)
            placement.operator_pick_result = create_pick_result(part_names, feeder_names)
            placement.adjusted_pick_position = RNG.choice(
                (
                    None,
                    Vec3(
                        uniform_round(0, 500.0),
                        uniform_round(0, 500.0),
                        uniform_round(0.0, 50.0),
                    ),
                )
            )
            placement.pick_timespan = RNG.choice((None, create_timespan()))
            placement.machine_align_count = RNG.randint(0, 5)
            placement.machine_align_result = create_machine_align_result(placement)
            placement.operator_align_result = create_operator_align_result()

    return flight
