# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Types designed to match ustreamer's response for /state

See:
- https://github.com/pikvm/ustreamer/blob/79bbafdc98a65bfac6551505c8d20313dfa0b785/src/ustreamer/http/server.c#L455
"""

from __future__ import annotations

from typing import Any

import pydantic


class Encoder(pydantic.BaseModel):
    quality: int = 0
    type: str = "HW"


class Resolution(pydantic.BaseModel):
    height: int = 720
    width: int = 1280


class Source(pydantic.BaseModel):
    captured_fps: int = 0
    desired_fps: int = 0
    online: bool = True
    resolution: Resolution = pydantic.Field(default_factory=Resolution)


class Stream(pydantic.BaseModel):
    clients: int = 0
    clients_stat: dict[str, Any] = pydantic.Field(default_factory=dict)
    queued_fps: int = 0


class StateResult(pydantic.BaseModel):
    encoder: Encoder = pydantic.Field(default_factory=Encoder)
    instance_id: str = ""
    source: Source = pydantic.Field(default_factory=Source)
    stream: Stream = pydantic.Field(default_factory=Stream)


class StateResponse(pydantic.BaseModel):
    ok: bool = True
    result: StateResult = pydantic.Field(default_factory=StateResult)
