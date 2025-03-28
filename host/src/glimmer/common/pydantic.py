# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Pydantic helpers."""

from typing import Annotated, Any, overload

import pydantic
from pydantic_core import core_schema


@overload
def model_replace[T: pydantic.BaseModel](val: T, /, **kwargs) -> T: ...
@overload
def model_replace[T: pydantic.BaseModel](val: T, _partial: T, /) -> T: ...
def model_replace[T: pydantic.BaseModel](val: T, _partial: T | None = None, /, **kwargs) -> T:
    """Helper for copying a model instance while replacing some fields.

    This is similar to pydantic's `model_copy`, but has some extra features & behaviors that make it more useful in
    practice.

    The first form updates fields from `**kwargs`:

    ```python
    result = model_replace(val, a=42, b="hello")
    ```

    This will copy `val` and update _only_ fields `a` and `b`. Unlike `model_copy`, it validates the new values.

    The second form updates fields from another instance:

    ```python
    result = model_replace(val, Example(a=42))
    ```

    This will copy `val` and update _only_ field `a`. Only the fields explicitly set will be updated. This is most
    useful for models that have defaults for every field.

    Refs:
    - https://github.com/pydantic/pydantic/discussions/3139
    - https://github.com/pydantic/pydantic/discussions/3416
    - https://github.com/pydantic/pydantic/discussions/8960
    """
    if _partial:
        return val.model_copy(update={field: getattr(_partial, field) for field in _partial.model_fields_set})

    return type(val).model_validate(val.model_dump(round_trip=True) | kwargs)


def model_validate_default[T: pydantic.BaseModel](
    model: type[T], value: T | dict | None, default: T
) -> tuple[T, pydantic.ValidationError | None]:
    """Like `model_validate`, but uses the given default if validation fails."""
    if value is None:
        return default, None
    try:
        return model.model_validate(value), None
    except pydantic.ValidationError as err:
        return default, err


def model_diff[T: pydantic.BaseModel](a: T, b: T) -> dict[str, Any]:
    """Returns the values from b where b differs from a."""
    result = {}
    for name in a.__class__.model_fields:
        if getattr(a, name) != getattr(b, name):
            result[name] = getattr(b, name)
    return result


class _ExceptionAsStrSchema:
    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        return core_schema.is_instance_schema(
            Exception,
            serialization=core_schema.to_string_ser_schema(),
        )


ExceptionAsStr = Annotated[Exception, _ExceptionAsStrSchema]
