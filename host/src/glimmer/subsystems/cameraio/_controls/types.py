# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Self


class ControlError(Exception):
    @classmethod
    def wrap(cls, msg: str, other: Exception) -> Self:
        err = cls(f"{msg}: {other}")
        err.__cause__ = other
        return err
