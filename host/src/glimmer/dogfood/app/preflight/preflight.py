# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

# from glimmer.dogfood.app.config.job_config import JobConfig
from glimmer.dogfood.app.preflight.types.placement import PlacementInfo
from glimmer.pnp import PickAndPlace

from . import pnp_adapters
from .types import (
    Board,
    Boards,
    ConfirmedBoards,
    ConfirmedFeeders,
    ConfirmedNozzleXY,
    ConfirmedNozzleXYZ,
    ConfirmedVisualHome,
    Feeder,
    Feeders,
    Fiducial,
    MeasureFiducialOptions,
    NozzleXY,
    NozzleXYZ,
    VisualHome,
)


@dataclass(kw_only=True, slots=True)
class Preflight:
    visual_home: VisualHome
    confirmed_visual_home: ConfirmedVisualHome | None = None

    primary_nozzle: NozzleXYZ
    confirmed_primary_nozzle: ConfirmedNozzleXYZ | None = None

    secondary_nozzle: NozzleXY
    confirmed_secondary_nozzle: ConfirmedNozzleXY | None = None

    feeders: Feeders
    confirmed_feeders: ConfirmedFeeders | None = None

    boards: Boards
    confirmed_boards: ConfirmedBoards | None = None

    @classmethod
    def create_from_job_config_and_pnp(cls, job_config: JobConfig, pnp: PickAndPlace) -> Preflight:
        return Preflight(
            visual_home=pnp_adapters.create_visual_home(pnp),
            feeders=Feeders().with_feeders(
                create_feeders_from_job_config(job_config),
            ),
            boards=Boards().with_boards(
                create_boards_from_job_config(job_config),
            ),
            primary_nozzle=pnp_adapters.create_primary_nozzle(pnp),
            secondary_nozzle=pnp_adapters.create_secondary_nozzle(pnp),
        )


def create_boards_from_job_config(job_config: JobConfig) -> Sequence[Board]:
    boards: list[Board] = []

    for b in job_config.enabled_boards.values():
        rough_pose = b.rough_pose

        fids = {}
        for f in b.enabled_fiducials.values():
            fid = Fiducial(
                name=f.name,
                board_name=b.name,
                board_position=f.position,
                position=rough_pose.board_to_world(f.position),
                options=MeasureFiducialOptions(
                    light_sensitivity=f.light_sensitivity,
                    diameter=f.diameter,
                ),
            )
            fids[fid.name] = fid

        placements = {}
        for p in b.placeable_placements.values():
            placement = PlacementInfo(
                name=p.name,
                part_name=p.part,
                position=p.position,
                rotation=p.rotation,
            )
            placements[placement.name] = placement

        boards.append(
            Board(
                name=b.name,
                rough_pose=b.rough_pose,
                # TODO: Eventually, this should allow loading a previously-measured pose, making the board location
                # step optional.
                fiducials=fids,
                placements=placements,
            )
        )

    return boards


def create_feeders_from_job_config(job_config: JobConfig) -> Sequence[Feeder]:
    feeders: list[Feeder] = []

    for f in job_config.enabled_feeders.values():
        if f.part_name is None:
            continue

        nozzle = job_config.parts[f.part_name].nozzle

        feeders.append(
            Feeder(
                name=f.name,
                nozzle=nozzle,
                part=f.part_name,
                position=f.pick_xyz,
            )
        )

    return feeders
