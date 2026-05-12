# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Generator, Sequence
from typing import Any, Self, override

import pydantic
from pydantic import BaseModel, ConfigDict

from glimmer.common.pathlib_ext import PathLikeOrStr
from glimmer.common.result import Err, Ok, Result

"""Basic tools for loading OpenPnP configuration files.

Ref:
- https://github.com/openpnp/openpnp/blob/5bd404cfc70f34103a3ca0fbb6b50c2b465f407c/src/main/java/org/openpnp/model/Configuration.java
"""


class ParseError(Exception):
    def __init__(self, message: str, cause: Exception | None = None):
        if cause is not None:
            message = f"{message}: {cause}"
        super().__init__(message)
        self.__cause__ = cause


def load_machine(path: PathLikeOrStr) -> Result[Machine]:
    try:
        tree = ET.parse(path)
    except ET.ParseError as err:
        return Err(ParseError("Failed to parse mXML", cause=err))

    machine_e = tree.getroot().find("machine")

    if machine_e is None:
        return Err(ParseError("No machine element found"))

    try:
        machine = Machine.from_xml(machine_e)
    except pydantic.ValidationError as err:
        return Err(ParseError("Failed to load machine from XML", cause=err))

    return Ok(machine)


# NOTE: This is just enough to parse the few things we need out of OpenPnP. If we wanted something more robust and
# complete, we'd probably want to use something like pydantic-xml.
class _XMLModel(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        alias_generator=lambda s: s.replace("_", "-"),
    )

    @classmethod
    def from_xml(cls, element: ET.Element) -> Self:
        data = dict(element.attrib)
        data.update(cls.destructure_xml_children(element))
        return cls.model_validate(data)

    @classmethod
    def destructure_xml_children(cls, element: ET.Element) -> Generator[tuple[str, Any]]:
        yield from ()


class XYZR(_XMLModel):
    x: float
    y: float
    z: float
    rotation: float
    units: str


class Nozzle(_XMLModel):
    id: str
    name: str
    head_offsets: XYZR

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "head-offsets":
                    yield (e.tag, XYZR.from_xml(e))
                case _:
                    pass


class Camera(_XMLModel):
    id: str
    name: str
    looking: str
    settle_time_ms: float | None
    settle_timeout_ms: float | None
    fps: float | None = None
    flip_x: bool | None = None
    flip_y: bool | None = None
    offset_x: float = 0
    offset_y: float = 0
    crop_width: float = 0
    crop_height: float = 0
    scale_width: float = 0
    scale_height: float = 0
    format_id: int | None = None
    units_per_pixel: XYZR | None = None
    image_units_per_pixel: XYZR | None = None
    default_z: float | None = None
    head_offsets: XYZR
    safe_z: float | None = None
    back_light_compensation: int | None = None
    brightness: int | None = None
    contrast: int | None = None
    exposure: int | None = None
    gain: int | None = None
    gamma: int | None = None
    hue: int | None = None
    power_line_frequency: int | None = None
    saturation: int | None = None
    sharpness: int | None = None
    white_balance: int | None = None
    camera_matrix: tuple[float, float, float, float, float, float, float, float, float] | None = None
    distortion_coefficients: tuple[float, float, float, float, float] | None = None

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "head-offsets" | "units-per-pixel":
                    yield e.tag, XYZR.from_xml(e)
                case "calibration":
                    for c in e:
                        if not c.text:
                            continue
                        yield c.tag, tuple(float(x.strip()) for x in c.text.split(","))
                case _:
                    yield e.tag, e.get("value", None)


class Head(_XMLModel):
    id: str
    name: str
    park_location: XYZR
    homing_fiducial_location: XYZR
    calibration_primary_fiducial_location: XYZR
    nozzles: Sequence[Nozzle]
    cameras: Sequence[Camera]

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "park-location" | "homing-fiducial-location" | "calibration-primary-fiducial-location":
                    yield e.tag, XYZR.from_xml(e)
                case "nozzles":
                    yield "nozzles", [Nozzle.from_xml(f) for f in e.findall("nozzle")]
                case "cameras":
                    yield "cameras", [Camera.from_xml(f) for f in e.findall("camera")]
                case _:
                    pass


class Machine(_XMLModel):
    heads: Sequence[Head]
    cameras: Sequence[Camera]

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "heads":
                    yield "heads", [Head.from_xml(f) for f in e.findall("head")]
                case "cameras":
                    yield "cameras", [Camera.from_xml(f) for f in e.findall("camera")]
                case _:
                    pass
