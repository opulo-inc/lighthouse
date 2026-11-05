# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.dogfood.app.checks import (
    bottom_camera,
    primary_nozzle,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood.app.flows import mechanical_home

from . import camera_connection, machine_connection


@dataclass(kw_only=True, slots=True, frozen=True, repr=False)
class Machine:
    machine_connection: machine_connection.IMachine
    camera_connection: camera_connection.IMachine
    mechanical_home: mechanical_home.IMachine
    visual_home: visual_home.IMachine
    primary_nozzle: primary_nozzle.IMachine
    bottom_camera: bottom_camera.IMachine
    secondary_nozzle: secondary_nozzle.IMachine


def create_machine_stub() -> Machine:
    return Machine(
        machine_connection=machine_connection.create_machine_stub(),
        camera_connection=camera_connection.create_machine_stub(),
        mechanical_home=mechanical_home.create_machine_stub(),
        visual_home=visual_home.create_machine_stub(),
        primary_nozzle=primary_nozzle.create_machine_stub(),
        bottom_camera=bottom_camera.create_machine_stub(),
        secondary_nozzle=secondary_nozzle.create_machine_stub(),
    )
