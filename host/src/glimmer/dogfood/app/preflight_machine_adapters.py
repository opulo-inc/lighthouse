# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app import preflight
from glimmer.dogfood.app.checks import (
    measurement,
)
from glimmer.dogfood.app.feeders import IService as Feeders
from glimmer.dogfood.app.preflight import (
    feeders,
    fiducial,
    review,
)
from glimmer.pnp import PickAndPlace
from glimmer.pnp.errors import DetectionError, PickAndPlaceError

from . import check_machine_adapters as cma


def create_machine(pnp: PickAndPlace, feeders: Feeders) -> preflight.Machine:
    return preflight.Machine(
        mechanical_home=cma.MechanicalHomeMachine(pnp=pnp),
        visual_home=cma.VisualHomeMachine(pnp=pnp),
        primary_nozzle=cma.PrimaryNozzleMachine(pnp=pnp),
        bottom_camera=cma.BottomCameraMachine(pnp=pnp),
        secondary_nozzle=cma.SecondaryNozzleMachine(pnp=pnp),
        feeders=FeedersMachine(pnp=pnp, feeders=feeders),
        boards=BoardsMachine(pnp=pnp),
        review=ReviewMachineService(pnp=pnp),
    )


@dataclass(kw_only=True, frozen=True)
class FeedersMachine(feeders.IMachine):
    pnp: PickAndPlace
    feeders: Feeders

    @override
    def initialize_feeders(self, feeders):
        return {feeder.name: result for feeder, result in self.feeders.initialize_all(feeders)}

    @override
    def get_default_pick_position(self):
        return Vec3(
            self.pnp.settings.homing_fiducial_position,
            self.pnp.settings.workplane_z + 5,
        )

    @override
    def move_nozzle(self, nozzle, position):
        self.pnp.move_nozzle_xy(nozzle, x=position.x, y=position.y, safe_z=True)
        self.pnp.move_nozzle_z(nozzle, z=position.z)

    @override
    def move_nozzle_to_safe_z(self, nozzle):
        self.pnp.move_safe_z()

    @override
    def check_feeder_presence(self, feeder):
        return self.feeders.initialize(feeder)


@dataclass(kw_only=True, frozen=True)
class BoardsMachine(fiducial.IMachine):
    pnp: PickAndPlace

    @override
    def measure_fiducial_position(self, starting_position, options):
        try:
            result = self.pnp.seek_fiducial(
                expected_position=starting_position,
                diameter=options.diameter,
                light_sensitivity=options.light_sensitivity,
                margin=options.margin,
            )
        except DetectionError as err:
            return Err(
                measurement.Error(
                    err.message,
                    image=err.annotated_image or err.image,
                    error=err,
                )
            )
        except PickAndPlaceError as err:
            return Err(measurement.Error(err.message, error=err))
        else:
            return Ok(
                measurement.XYMeasurement(
                    result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def move_head(self, position):
        self.pnp.move_xy(*position)


@dataclass
class ReviewMachineService(review.IMachine):
    pnp: PickAndPlace

    @override
    def move_to_park(self):
        self.pnp.move_safe_z()
        self.pnp.move_xy(*self.pnp.settings.park_position)

    @override
    def move_head(self, position):
        self.pnp.move_xy(*position)

    @override
    def move_nozzle(self, nozzle, position) -> None:
        self.pnp.move_nozzle_xy(nozzle, *position.xy)
        self.pnp.move_nozzle_z(nozzle, position.z)
