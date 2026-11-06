# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.dogfood.app.checks import bottom_camera, primary_nozzle, secondary_nozzle
from glimmer.dogfood.app.flows import mechanical_home, visual_home
from glimmer.dogfood.app.preflight import (
    feeders,
    fiducial,
    review,
)


@dataclass(kw_only=True, slots=True, frozen=True, repr=False)
class Machine:
    mechanical_home: mechanical_home.IMachine
    visual_home: visual_home.IMachine
    primary_nozzle: primary_nozzle.IMachine
    bottom_camera: bottom_camera.IMachine
    secondary_nozzle: secondary_nozzle.IMachine
    feeders: feeders.IMachine
    boards: fiducial.IMachine
    review: review.IMachine


def create_machine_stub() -> Machine:
    return Machine(
        mechanical_home=mechanical_home.create_machine_stub(),
        visual_home=visual_home.create_machine_stub(),
        primary_nozzle=primary_nozzle.create_machine_stub(),
        bottom_camera=bottom_camera.create_machine_stub(),
        secondary_nozzle=secondary_nozzle.create_machine_stub(),
        feeders=feeders.create_machine_stub(),
        boards=fiducial.create_machine_stub(),
        review=review.create_machine_stub(),
    )
