# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Tools for dealing with coordinate spaces and transforming values between them.

`SpatialTransform` is essentially a wrapper over transformation matrices that describe how to move from one coordinate
space to another. For example, an it would be used to convert pixel coordinates in an image taken by a camera to
millimeter coordinates used to control the machine.

The related `Pose` classes combine one or more transformations with additional contextual information such as position
to provide higher-level ways of interacting with coordinate spaces.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from glimmer.common.geometry import Matrix3


@dataclass(slots=True, frozen=True, kw_only=True)
class SpatialTransform:
    """This holds both forward and reverse matrices for moving between two coordinate spaces."""

    name: str
    """An optional name describing the space, for example, model->world."""

    forward: Matrix3
    """The forward matrix transforms from source space to destination space."""

    reverse: Matrix3
    """The reverse matrix transforms from destination space to source space."""

    @classmethod
    def create(
        cls,
        forward: Matrix3 | None = None,
        reverse: Matrix3 | None = None,
        name: str | None = None,
    ):
        if forward is None and reverse is not None:
            forward = reverse.inverse()
        if reverse is None and forward is not None:
            reverse = forward.inverse()
        if forward is None or reverse is None:
            msg = f"{cls.__name__}.create() requires at least one of forward or reverse"
            raise ValueError(msg)

        return cls(forward=forward, reverse=reverse, name=name or "unnamed")

    def inverse(self, name: str | None = None) -> Self:
        """Returns the inverse of this space transform, mapping destination space to source space."""
        return self.__class__(
            forward=self.reverse,
            reverse=self.forward,
            name=name or f"inverse of {self.name}",
        )


@dataclass(slots=True, frozen=True, kw_only=True)
class SpatiallyMappedValue[T]:
    """A value wrapper that holds two versions of a value (`src` and `dst`) related by a spatial transformation
    (`transform`).

    Useful when you need to keep track of a value in both source and destination spaces.
    """

    src: T
    dst: T
    transform: SpatialTransform
