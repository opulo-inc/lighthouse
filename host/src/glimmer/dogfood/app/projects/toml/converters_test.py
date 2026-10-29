# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Angle
from glimmer.dogfood.app.job import models as job_m

from . import converters
from . import schema as s


def test_create_part_from_schema():
    job = job_m.Job()
    schema_part = s.Part.model_validate(
        dict(
            name="part1",
            thickness=1,
            size=2,
            nozzle="left",
            light_sensitivity=3,
            use_visual_align=True,
            rotation_in_tape=Angle(degrees=90),
        )
    )

    part = converters.part_from_schema(job, schema_part)

    assert part.name == schema_part.name
    assert part.thickness == schema_part.thickness
    assert part.size == (schema_part.size, schema_part.size)
    assert part.nozzle == schema_part.nozzle
    assert part.light_sensitivity == schema_part.light_sensitivity
    assert part.use_visual_align == schema_part.use_visual_align
    assert part.rotation_in_tape == schema_part.rotation_in_tape
