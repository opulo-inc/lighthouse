# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.result import Err, Ok, Result
from glimmer.dogfood.app.feeders import PhotonFeeder
from glimmer.dogfood.app.job.models import Board, Fiducial, Job, Part, Placement

from .model import Project

"""
Basic kicad .pos file importer.

Given a `.pos` file like this:

```
# Ref     Val         Package                                  PosX       PosY       Rot  Side
C1        100nF       C_0805_2012Metric                     15.0985    35.5456  -90.0000  top
```

It will create a `Job` instance with a single `Board` containing each placement. It will additionally create `Part`
and `Feeder` instances for each unique part. It cannot fill in part dimensions or tape information, so that is left
default.
"""


@dataclass
class ImportError(ValueError):
    message: str


def import_from_file(path: str | Path) -> Result[Project, ImportError]:
    path = Path(path)
    with path.open("r") as reader:
        return _import(path.stem, reader)


def import_from_str(name: str, content: str) -> Result[Project, ImportError]:
    reader = io.StringIO(content)
    return _import(name, reader)


def _import(name: str, reader: io.TextIOBase) -> Result[Project, ImportError]:
    name = Path(name).stem

    job = Job(name=name)
    board = Board(job=job, name=f"{name}-board")

    for n, line in enumerate(reader.readlines(), 1):
        if line.startswith("#") or not line.strip():
            continue

        values = [x.strip() for x in line.split()]

        if len(values) != 7:
            msg = f"could not parse line {n}: {line.strip()}: expected 7 values, got {len(values)}"
            return Err(ImportError(msg))

        ref, val, package, posx, posy, rot, _ = values

        try:
            position = Vec2(float(posx), float(posy))
            rotation = Angle(degrees=float(rot))
        except ValueError as e:
            msg = f"could not parse line {n}: {line.strip()}: {e!s}"
            return Err(ImportError(msg))

        if ref.lower().startswith("fid"):
            Fiducial(
                board=board,
                name=ref,
                position=position,
            )

        else:
            Placement(
                board=board,
                name=ref,
                part=f"{package}_{val}",
                position=position,
                rotation=rotation,
                value=val,
                package=package,
            )

    if len(board.placements) == 0:
        return Err(ImportError("no placements found"))

    unique_parts = sorted({p.part for p in board.placements.values() if p.part is not None})
    feeders = []

    for part_name in unique_parts:
        Part(
            job=job,
            name=part_name,
            thickness=0.0,
            size=Vec2(0.0, 0.0),
            nozzle="left",
        )
        feeders.append(
            PhotonFeeder(
                name=f"{part_name}-feeder",
                part=part_name,
            )
        )

    return Ok(Project(job=job, feeders=feeders))
