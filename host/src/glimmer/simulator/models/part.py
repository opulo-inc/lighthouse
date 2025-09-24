# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import overload

from glimmer.common.geometry import (
    Angle,
    AngleOrDegrees,
    BBox3,
    Matrix3,
    OBBox2,
    Vec2,
    Vec2Like,
    Vec3,
)

from ._name_generator import NameGenerator
from .part_definition import PartDefinition

_NAME_GENERATOR = NameGenerator(prefix="board:")


@dataclass(kw_only=True)
class Part:
    """An instance of a part."""

    name: str
    definition: PartDefinition

    _z: float | Callable[..., float] = 0
    _pose: Matrix3 | Callable[..., Matrix3] = field(init=False, default_factory=Matrix3.create_identity)

    @classmethod
    def create(
        cls,
        *,
        definition: PartDefinition | str,
        name: str | None,
        position: Vec2Like,
        rotation: AngleOrDegrees = 0,
        z_top: float | None = None,
        z_bottom: float | None = None,
    ) -> Part:
        definition = PartDefinition.create(definition)

        if z_bottom is not None:
            z = z_bottom + definition.thickness
        else:
            z = z_top or 0

        part = cls(
            name=name or _NAME_GENERATOR(),
            definition=definition,
            _z=z,
        )

        part.set_pose(position=position, rotation=rotation)

        return part

    def r(self) -> Angle:
        return self.pose().map_direction(Angle(degrees=0))

    def xy(self) -> Vec2:
        return self.pose().map_origin()

    def z(self) -> float:
        if isinstance(self._z, Callable):
            return self._z()
        return self._z

    def xyz(self) -> Vec3:
        return Vec3(self.xy(), self.z())

    def top_z(self) -> float:
        return self.z()

    def bottom_z(self) -> float:
        return self.z() - self.thickness()

    def thickness(self) -> float:
        return self.definition.thickness

    @overload
    def set_pose(self, pose: Matrix3 | Callable[..., Matrix3], /, *, z: Callable[..., float] | float | None = None): ...

    @overload
    def set_pose(
        self, *, position: Vec2Like, rotation: AngleOrDegrees, z: Callable[..., float] | float | None = None
    ): ...

    def set_pose(
        self,
        matrix: Matrix3 | Callable[..., Matrix3] | None = None,
        *,
        position: Vec2Like = (0, 0),
        rotation: AngleOrDegrees = 0,
        z: Callable[..., float] | float | None = None,
    ):
        if z is not None:
            self._z = z

        if matrix is not None:
            self._pose = matrix
        else:
            self._pose = Matrix3.create_translation(position) @ Matrix3.create_rotation(rotation)

    def pose(self) -> Matrix3:
        if isinstance(self._pose, Callable):
            return self._pose()
        return self._pose

    def posed_obb(self) -> OBBox2:
        pose = self.pose()
        bb = self.definition.bbox2()
        obb = OBBox2.create_from_bbox2(bb)
        return obb.transform(pose)

    def posed_bb3(self) -> BBox3:
        # NOTE: This isn't a "perfect" bounding box because we don't have an OBBox3 class, so this just approximates
        # it using the bounding BBox2 of the posed OBBox2.
        posed_obb: OBBox2 = self.posed_obb()

        z = self.z()
        thickness = self.definition.thickness

        bb2 = posed_obb.bbox2
        bb3 = BBox3(Vec3(bb2.start, z), Vec3(bb2.end, z - thickness))
        return bb3
