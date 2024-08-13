# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from glimmer.common.math import Vec2D
from glimmer.common.result import Ok, is_ok

from ._calibrate import Calibrator
from ._measure import FiducialMeasurement, MeasurerStub
from ._move import MoverStub


def test_perform_xy_calibration():
    mover = MoverStub()
    measurer = MeasurerStub(mover)
    calibrator = Calibrator(mover, measurer)

    measurer.perform_measurement_result = lambda *_, **__: Ok(
        FiducialMeasurement(center=Vec2D(49, 51), diameter=Decimal(1)),
    )

    result = calibrator.perform_xy_calibration()

    assert is_ok(result)

    assert mover.state.measured_homing_fiducial_location == Vec2D(49, 51)
