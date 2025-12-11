# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.dogfood.app.preflight import (
    check_bottom_camera,
    check_feeders,
    check_fiducial,
    check_mechanical_home,
    check_primary_nozzle,
    check_secondary_nozzle,
    check_visual_home,
    review,
)


class IMachineServices(Protocol):
    def for_check_mechanical_home(self) -> check_mechanical_home.IMachineService: ...
    def for_check_visual_home(self) -> check_visual_home.IMachineService: ...
    def for_check_primary_nozzle(self) -> check_primary_nozzle.IMachineService: ...
    def for_check_bottom_camera(self) -> check_bottom_camera.IMachineService: ...
    def for_check_secondary_nozzle(self) -> check_secondary_nozzle.IMachineService: ...
    def for_check_feeders(self) -> check_feeders.IMachineService: ...
    def for_check_boards(self) -> check_fiducial.IMachineService: ...
    def for_review(self) -> review.IMachineService: ...


@dataclass(kw_only=True)
class MachineServicesStub(IMachineServices):
    for_check_mechanical_home_: check_mechanical_home.MachineServiceStub = field(
        default_factory=check_mechanical_home.MachineServiceStub
    )
    for_check_visual_home_: check_visual_home.MachineServiceStub = field(
        default_factory=check_visual_home.MachineServiceStub,
    )
    for_check_primary_nozzle_: check_primary_nozzle.MachineServiceStub = field(
        default_factory=check_primary_nozzle.MachineServiceStub,
    )
    for_check_bottom_camera_: check_bottom_camera.MachineServiceStub = field(
        default_factory=check_bottom_camera.MachineServiceStub
    )
    for_check_secondary_nozzle_: check_secondary_nozzle.MachineServiceStub = field(
        default_factory=check_secondary_nozzle.MachineServiceStub,
    )
    for_check_feeders_: check_feeders.MachineServiceStub = field(
        default_factory=check_feeders.MachineServiceStub,
    )
    for_check_boards_: check_fiducial.MachineServiceStub = field(
        default_factory=check_fiducial.MachineServiceStub,
    )
    for_review_: review.MachineServiceStub = field(
        default_factory=review.MachineServiceStub,
    )

    @override
    def for_check_mechanical_home(self):
        return self.for_check_mechanical_home_

    @override
    def for_check_visual_home(self):
        return self.for_check_visual_home_

    @override
    def for_check_primary_nozzle(self):
        return self.for_check_primary_nozzle_

    @override
    def for_check_bottom_camera(self):
        return self.for_check_bottom_camera_

    @override
    def for_check_secondary_nozzle(self):
        return self.for_check_secondary_nozzle_

    @override
    def for_check_feeders(self):
        return self.for_check_feeders_

    @override
    def for_check_boards(self):
        return self.for_check_boards_

    @override
    def for_review(self):
        return self.for_review_
