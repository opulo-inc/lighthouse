# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger.pnp_robots import PnPNozzleXYZRobot
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.app.preflight import check_feeders, check_mechanical_home, preflight
from glimmer.dogfood.framework import Err, Ok
from glimmer.pnp import PickAndPlace
from glimmer.pnp.errors import PickAndPlaceError


@dataclass(kw_only=True, slots=True, frozen=True)
class PreflightMachineServices(preflight.IMachineServices):
    pnp: PickAndPlace
    feeders: PhotonFeeders

    @override
    def for_check_mechanical_home(self):
        return CheckMechanicalHomeMachineService(pnp=self.pnp)

    @override
    def for_check_feeders(self):
        return CheckFeedersMachineService(pnp=self.pnp, feeders=self.feeders)


@dataclass(kw_only=True, slots=True, frozen=True)
class CheckMechanicalHomeMachineService(check_mechanical_home.IMachineService):
    pnp: PickAndPlace

    @override
    def is_mechanically_homed(self):
        return self.pnp.is_homed()

    @override
    def prepare_for_mechanical_home(self):
        self.pnp.disable_steppers()

    @override
    def mechanical_home(self):
        try:
            self.pnp.home()
        except PickAndPlaceError as err:
            return Err(err)
        else:
            return Ok(None)


@dataclass(kw_only=True, frozen=True)
class CheckFeedersMachineService(check_feeders.IMachineService):
    pnp: PickAndPlace
    feeders: PhotonFeeders

    @override
    def initialize_feeders(self):
        self.feeders.initialize_feeders()
        present_feeders = tuple(feeder.name for feeder in self.feeders.present_feeders)
        return present_feeders

    @override
    def fallback_feeder_pick_xyz(self):
        return Vec3(self.pnp.settings.homing_fiducial_position, self.pnp.settings.workplane_z + 5)

    @override
    def create_feeder_pick_xyz_robot(self, nozzle):
        return PnPNozzleXYZRobot(self.pnp, nozzle=nozzle)

    @override
    def check_feeder_presence(self, feeder):
        photon_feeder = self.feeders.feeders[feeder]
        photon_feeder.initialize()
        return photon_feeder.is_present
