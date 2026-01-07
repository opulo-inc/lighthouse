# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal

from glimmer.common.schema import Schema
from glimmer.dogfood2.app.job import models as job_m
from glimmer.dogfood2.app.job import rpc_schema as job_s

from . import model as m
from .model import ItemView, State, ViewableItemKey
from .values import CalibrationInfo


class Review(Schema, frozen=True):
    job: job_s.Job
    state: State
    current_view: ItemView | None
    current_item_key: ViewableItemKey | None
    current_item: (
        Literal["visual_home"] | Literal["bottom_camera"] | job_s.Feeder | job_s.Fiducial | job_s.Placement | None
    )
    calibration_info: CalibrationInfo

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, review: m.Review):
        # It's somewhat wasteful to duplicate the information that's in `job` and copy it over to `current_item`, but
        # it makes the client's life easier.
        match review.current_item:
            case job_m.Feeder() as feeder:
                current_item = job_s.Feeder.from_model(feeder)
            case job_m.Fiducial() as fiducial:
                current_item = job_s.Fiducial.from_model(fiducial)
            case job_m.Placement() as placement:
                current_item = job_s.Placement.from_model(placement)
            case str() | None as current_item:
                pass

        return cls(
            job=job_s.Job.from_model(review.job),
            state=review.state,
            current_view=review.current_view,
            current_item=current_item,
            current_item_key=review.current_item_key,
            calibration_info=review.calibration_info,
            was_started=review.was_started,
            was_completed=review.was_completed,
            was_skipped=review.was_skipped,
            was_cancelled=review.was_cancelled,
            is_done=review.is_done,
        )
