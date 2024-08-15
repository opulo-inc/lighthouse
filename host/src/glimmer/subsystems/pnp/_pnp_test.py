# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from glimmer.common.math import Vec2D
from glimmer.common.math.vec3d import Vec3D
from glimmer.common.result import Ok, is_ok
from glimmer.subsystems.pnp._pneumatics import PneumaticsStub

from ._calibrate import Calibrator
from ._measure import FiducialMeasurement, MeasurerStub
from ._move import MoverStub
from ._pnp import PickAndPlace


def test_pnp_bootstrap():
    mover = MoverStub()
    measurer = MeasurerStub(mover)
    calibrator = Calibrator(mover, measurer)
    pneumatics = PneumaticsStub()
    pnp = PickAndPlace(mover=mover, pneumatics=pneumatics, measurer=measurer, calibrator=calibrator)
    pnp.config.homing_fiducial_location = Vec2D(50, 50)

    # Connect
    assert not pnp.state.is_connected
    pnp.handle_machine_connected()

    assert pnp.state.is_connected

    # Home
    homed = pnp.calibrate_home()
    assert is_ok(homed)

    assert pnp.state.is_homed

    # Calibrate X/Y
    measurer.perform_measurement_result = lambda *_, **__: Ok(
        FiducialMeasurement(center=Vec2D(49, 51), diameter=Decimal(1)),
    )

    calibrated = pnp.calibrate_xy()
    assert is_ok(calibrated)

    assert pnp.state.is_xy_calibrated
    assert pnp.mover.state.xy_offset == Vec2D(-1, 1)

    # Move
    result = pnp.move(Vec3D(100, 100, 50))
    assert is_ok(result)
