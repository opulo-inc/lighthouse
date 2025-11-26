# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import JoggerXYZ
from glimmer.dogfood.framework import Schema

from . import model as m
from .service import CheckPrimaryNozzleService


class State(Schema, frozen=True):
    check: CheckPrimaryNozzle
    jogger: JoggerXYZ.Summary

    @classmethod
    def from_service(cls, service: CheckPrimaryNozzleService):
        return cls.model_construct(
            check=CheckPrimaryNozzle.from_model(
                service.check,
            ),
            jogger=service.jogger.summary,
        )


class CheckPrimaryNozzle(Schema, frozen=True):
    state: m.State
    name: str
    reference_position: Vec3
    initial_offset: Vec3
    position: Vec3
    initial_position: Vec3
    offset: Vec3

    was_skipped: bool

    @classmethod
    def from_model(cls, check: m.CheckPrimaryNozzle):
        return cls.model_construct(
            state=check.state,
            name=check.name,
            reference_position=check.reference_position,
            initial_offset=check.initial_offset,
            initial_position=check.initial_position,
            position=check.position,
            offset=check.offset,
        )


State.model_rebuild()
CheckPrimaryNozzle.model_rebuild()
