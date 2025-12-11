# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal

from glimmer.common.schema import Schema

# TODO: Move this into Job
from ...setup_job import schema as job_schema
from . import model as m

type ItemKey = (
    Literal["reference"]
    | tuple[Literal["feeder"], str]
    | tuple[Literal["fiducial"], str, str]
    | tuple[Literal["placement"], str, str]
)


class Review(Schema, frozen=True):
    job: job_schema.Job
    state: m.State
    current_view: m.ItemView | None
    current_item: ItemKey | None

    @classmethod
    def from_model(cls, review: m.Review):
        match review.current_item:
            case None:
                current_item = None
            case "reference":
                current_item = "reference"
            case m.Feeder() as feeder:
                current_item = ("feeder", feeder.name)
            case m.Fiducial() as fiducial:
                current_item = ("fiducial", fiducial.board.name, fiducial.name)
            case m.Placement() as placement:
                current_item = ("placement", placement.board.name, placement.name)

        return cls(
            job=job_schema.Job.from_model(review.job),
            state=review.state,
            current_view=review.current_view,
            current_item=current_item,
        )
