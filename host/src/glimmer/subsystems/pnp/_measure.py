# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass

import pydantic

from glimmer.common.math import Vec2D, Vec3D

from ._move import ActionMoveTo, MotionParams, MoveError, generate_move, generate_move_to_safe_z


def generate_measure(
    measure_location: Vec2D, attempts: int, motion_params: MotionParams
) -> Generator[ActionMoveTo | MoveError | ActionRunVisionScript | MeasureError | MeasureResult, VisionResult, None]:
    yield from generate_move_to_safe_z(motion_params.config)

    dest3d = Vec3D(measure_location.x, measure_location.y, motion_params.config.safe_z)

    for _ in range(attempts):
        yield from generate_move(
            destination=dest3d,
            motion_params=motion_params,
            safe_z=False,
        )

        result: VisionResult = yield ActionRunVisionScript(script="TODO")

        if result.is_valid:
            yield MeasureResult()
            return

    msg = f"Couldn't obtain valid measurement after {attempts} attempts"
    yield MeasureError(msg)


@dataclass
class ActionRunVisionScript:
    script: str


# TODO: This should likely be defined over in the vision service, but it gets to hang out here for now.
class VisionResult(pydantic.BaseModel):
    is_valid: bool


class MeasureResult(pydantic.BaseModel):
    pass


class MeasureError(Exception):
    pass
