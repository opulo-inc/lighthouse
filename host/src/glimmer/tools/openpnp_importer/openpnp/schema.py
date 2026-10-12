# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Generator, Sequence
from typing import Any, Literal, Self, override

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
    return _parse_xml(path, Machine)


def load_board(path: PathLikeOrStr) -> Result[Board]:
    return _parse_xml(path, Board)


def load_job(path: PathLikeOrStr) -> Result[Job]:
    return _parse_xml(path, Job)


def load_parts(path: PathLikeOrStr) -> Result[Parts]:
    return _parse_xml(path, Parts)


def load_packages(path: PathLikeOrStr) -> Result[Packages]:
    return _parse_xml(path, Packages)


def _parse_xml[T: _XMLModel](path: PathLikeOrStr, model: type[T]) -> Result[T, ParseError]:
    try:
        tree = ET.parse(path)
    except ET.ParseError as err:
        return Err(ParseError(f"Failed to parse {path}", cause=err))

    root = tree.getroot()

    try:
        value = model.from_xml(root)
    except pydantic.ValidationError as err:
        return Err(ParseError(f"Failed to load {model.__name__} from {path}", cause=err))

    return Ok(value)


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
        data.update({k.replace("_", "-"): v for k, v in cls.destructure_xml_children(element)})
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


class Axis(_XMLModel):
    id: str
    name: str
    type: str
    letter: str | None = None
    backlash_compensation_method: str | None = None
    backlash_speed_factor: float | None = None
    home_coordinate: float = 0
    backlash_offset: float | None = None
    sneak_up_offset: float | None = None
    soft_limit_low: float | None = None
    soft_limit_high: float | None = None
    safe_zone_low: float | None = None
    safe_zone_high: float | None = None
    feedrate_per_second: float | None = None
    acceleration_per_second_2: float | None = None
    jerk_per_second_3: float | None = None

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case _:
                    yield e.tag, e.get("value", None)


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
    calibration_primary_fiducial_location: XYZR | None = None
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


class PhotonFeederSlot(_XMLModel):
    address: int
    location: XYZR | None = None

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "location":
                    yield "location", XYZR.from_xml(e)
                case _:
                    pass


class Machine(_XMLModel):
    axes: Sequence[Axis]
    heads: Sequence[Head]
    cameras: Sequence[Camera]
    discard_location: XYZR | None = None
    photon_feeder_slots: Sequence[PhotonFeederSlot] = ()

    @classmethod
    @override
    def from_xml(cls, element: ET.Element) -> Self:
        if element.tag == "openpnp-machine" and (e := element.find("machine")) is not None:
            element = e
        return super().from_xml(element)

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "axes":
                    yield "axes", [Axis.from_xml(f) for f in e.findall("axis")]
                case "heads":
                    yield "heads", [Head.from_xml(f) for f in e.findall("head")]
                case "cameras":
                    yield "cameras", [Camera.from_xml(f) for f in e.findall("camera")]
                case "discard-location":
                    yield "discard-location", XYZR.from_xml(e)
                case "properties":
                    for p in e.findall("entry"):
                        if (key_e := p.find("string")) is None:
                            continue

                        match key_e.text:
                            case "PhotonFeeder.FeederSlots":
                                yield (
                                    "photon-feeder-slots",
                                    [PhotonFeederSlot.from_xml(f) for f in p.findall("object/slots/slot")],
                                )
                            case _:
                                continue
                case _:
                    pass


class Placement(_XMLModel):
    id: str
    side: str
    part_id: str
    type: Literal["Placement", "Fiducial"]
    enabled: bool
    location: XYZR

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "location":
                    yield "location", XYZR.from_xml(e)
                case _:
                    pass


class Board(_XMLModel):
    name: str
    dimensions: XYZR
    placements: Sequence[Placement]

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        yield "name", element.get("name", "").removesuffix(".board.xml")
        for e in element:
            match e.tag:
                case "dimensions":
                    yield "dimensions", XYZR.from_xml(e)
                case "placements":
                    yield "placements", [Placement.from_xml(f) for f in e.findall("placement")]
                case _:
                    pass


class JobBoard(_XMLModel):
    id: str
    file_name: str
    side: str
    location: XYZR

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "location":
                    yield "location", XYZR.from_xml(e)
                case _:
                    pass


class Job(_XMLModel):
    boards: Sequence[JobBoard]

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        root_panel = element.find("root-panel")
        children = root_panel.find("children") if root_panel is not None else None

        if children is None:
            return

        yield (
            "boards",
            [
                JobBoard.from_xml(f)
                for f in children.findall("object")
                if f.get("class") == "org.openpnp.model.BoardLocation"
            ],
        )


class Part(_XMLModel):
    id: str
    package_id: str | None
    height: float = 0


class Parts(_XMLModel):
    parts: dict[str, Part]

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        yield "parts", {f.get("id"): Part.from_xml(f) for f in element.findall("part")}


class Pad(_XMLModel):
    name: str
    x: float
    y: float
    width: float
    height: float
    rotation: float
    mark: bool = True
    roundness: float = 0


class Package(_XMLModel):
    id: str
    body_width: float = 0
    body_height: float = 0
    outer_dimension: float = 0
    inner_dimension: float = 0
    pads: Sequence[Pad] = ()

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        for e in element:
            match e.tag:
                case "footprint":
                    yield from e.attrib.items()
                    yield "pads", [Pad.from_xml(f) for f in e.findall("pad")]
                case _:
                    pass


class Packages(_XMLModel):
    packages: dict[str, Package]

    @override
    @classmethod
    def destructure_xml_children(cls, element: ET.Element):
        yield "packages", {f.get("id"): Package.from_xml(f) for f in element.findall("package")}
