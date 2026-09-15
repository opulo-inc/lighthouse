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


class InvalidModelError(Error):
    def __init__(self, model: type, *args: object) -> None:
        msg = f"{model!r} is not a valid model for this store"
        super().__init__(msg, *args)


class NotAModelError(Error):
    def __init__(self, model: object, *args: object) -> None:
        msg = f"Attempted to call get() with non-type {model!r}"
        super().__init__(msg, *args)


class NotAValueError(Error):
    def __init__(self, value: object, *args: object) -> None:
        msg = f"Attempted to call save() with non-value {value!r}, expected an instance of a model class"
        super().__init__(msg, *args)
