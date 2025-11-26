# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any

from loglady import CapturedException
from pydantic import BaseModel

from . import result


class Schema(
    BaseModel,
    extra="allow",
    frozen=True,
):
    pass


# TODO: Move this somewhere better


class Ok[T = Any](Schema, frozen=True):
    value: T | None

    @classmethod
    def from_ok(cls, ok: result.Ok):
        return cls(value=ok.value)


class Err(Schema, frozen=True):
    error: CapturedException

    @classmethod
    def from_err(cls, err: result.Err):
        return cls(
            error=CapturedException.create(err.error, stack_limit=5),
        )


type Result[T = Any, ErrT = Err] = Ok[T] | ErrT


def create_result[T = Any](r: result.Result[T]) -> Result[T]:
    match r:
        case result.Ok():
            return Ok.from_ok(r)
        case result.Err():
            return Err.from_err(r)
