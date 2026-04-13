# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

type ControlValue = int | str | bool
type ControlList = Sequence[Control]
type ControlValuesMap = Mapping[int, ControlValue]


@dataclass(kw_only=True, slots=True, frozen=True)
class BaseControl:
    type: str
    id: int
    name: str
    description: str
    flags: Flags
    value: Any
    default: Any


@dataclass(kw_only=True, slots=True, frozen=True)
class UnknownControl(BaseControl):
    type: Literal["unknown"] = "unknown"
    value: Any
    default: Any


@dataclass(kw_only=True, slots=True, frozen=True)
class BoolControl(BaseControl):
    type: Literal["bool"] = "bool"
    value: bool
    default: bool


@dataclass(kw_only=True, slots=True, frozen=True)
class IntControl(BaseControl):
    type: Literal["int"] = "int"
    value: int
    default: int
    min: int
    max: int
    step: int


@dataclass(kw_only=True, slots=True, frozen=True)
class MenuControl(BaseControl):
    type: Literal["menu"] = "menu"
    value: int
    default: int
    options: Mapping[int, str]


type Control = UnknownControl | BoolControl | IntControl | MenuControl


@dataclass(kw_only=True, slots=True, frozen=True)
class Flags:
    # See https://kernel.org/doc/html/latest/userspace-api/media/v4l/vidioc-queryctrl.html#control-flags

    is_disabled: bool = False
    """control is permanently disabled and should be ignored"""

    is_grabbed: bool = False
    """control is temporarily unchangeable"""

    is_read_only: bool = False
    """control is permanently read only"""

    is_update: bool = False
    """modifying control can cause other controls to change"""

    is_inactive: bool = False
    """control is not applicable to the current configuration"""

    is_slider: bool = False
    """control should be shown as a slider"""

    is_write_only: bool = False
    """control can only be set, never read"""

    is_volatile: bool = False
    """control may continuously change"""
