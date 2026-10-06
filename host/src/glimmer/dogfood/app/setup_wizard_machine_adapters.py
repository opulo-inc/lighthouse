# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app import setup_wizard
from glimmer.pnp import PickAndPlace

from . import check_machine_adapters as cma


def create_machine(pnp: PickAndPlace) -> setup_wizard.Machine:
    return setup_wizard.Machine(
        mechanical_home=cma.MechanicalHomeMachine(pnp=pnp),
        visual_home=cma.VisualHomeMachine(pnp=pnp),
        primary_nozzle=cma.PrimaryNozzleMachine(pnp=pnp),
        bottom_camera=cma.BottomCameraMachine(pnp=pnp),
        secondary_nozzle=cma.SecondaryNozzleMachine(pnp=pnp),
    )
