# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations


class Error(RuntimeError):
    """Base error for all store errors"""


class ReadOnlyError(Error):
    def __init__(self, *args: object) -> None:
        msg = "Attempted to write to a read-only session"
        super().__init__(msg, *args)


class DoesNotExistError(Error):
    def __init__(self, model_or_msg: type | str | None = None, *args: object) -> None:
        match model_or_msg:
            case str() as msg:
                pass
            case None:
                msg = "Value not found in store"
            case _ as model:
                msg = f"{model!r} not found in store"
        super().__init__(msg, *args)
