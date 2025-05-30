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
from typing import Any, Self, override

import pydantic
import pydantic_core

from glimmer.common.pydantic_ext import custom_type_as_dict_schema

from .matrix3 import Matrix3


class SpatialTransform:
    """Spatial transforms holds both forward and reverse matrices for moving between two coordinate spaces."""

    __slots__ = ("_forward", "_reverse")
    _forward: Matrix3 | None
    _reverse: Matrix3 | None

    def __init__(
        self,
        forward: Matrix3 | None = None,
        reverse: Matrix3 | None = None,
    ):
        super().__init__()
        if forward is None and reverse is None:
            msg = f"{self.__class__.__name__} requires at least one of forward or reverse"
            raise ValueError(msg)

        self._forward = forward
        self._reverse = reverse

    #
    # Properties
    #

    @property
    def forward(self):
        """The forward matrix transforms from source space to destination space."""
        if self._forward is None:
            assert self._reverse is not None
            self._forward = self._reverse.inverse()
        return self._forward

    @property
    def reverse(self):
        """The reverse matrix transforms from destination space to source space."""
        if self._reverse is None:
            assert self._forward is not None
            self._reverse = self._forward.inverse()
        return self._reverse

    #
    # Operations
    #

    def inverse(self) -> Self:
        """Returns the inverse of this space transform, mapping destination space to source space."""
        return self.__class__(
            forward=self.reverse,
            reverse=self.forward,
        )

    #
    # Python object methods
    #

    @override
    def __hash__(self):
        return hash((self.forward, self.reverse))

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return self.forward == other.forward and self.reverse == other.reverse

    #
    # Pydantic
    #

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        return custom_type_as_dict_schema(cls=cls, fields=dict(forward=Matrix3, reverse=Matrix3), handler=handler)


@dataclass(slots=True, frozen=True, kw_only=True)
class SpatiallyMappedValue[T]:
    """A value wrapper that holds two versions of a value (`src` and `dst`) related by a spatial transformation
    (`transform`).

    Useful when you need to keep track of a value in both source and destination spaces.
    """

    src: T
    dst: T
    transform: SpatialTransform
