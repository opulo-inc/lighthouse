# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Extensions for dataclasses"""

import dataclasses
from collections.abc import Sequence
from dataclasses import MISSING, Field, fields
from typing import Any, ClassVar, Protocol


class DataclassInstance(Protocol):
    """Typedef for dataclass instances, since there isn't one in the standard library."""

    __dataclass_fields__: ClassVar[dict[str, Field[Any]]]


def shallow_asdict(obj: DataclassInstance) -> dict[str, Any]:
    """Similar to `dataclasses.asdict()`, but does not recurse or copy objects.

    An example use case for this is a dataclass that acts as a fancy `TypedDict` for collecting keyword args for
    methods.
    """
    return {field.name: getattr(obj, field.name) for field in dataclasses.fields(obj)}


def reset_fields(obj: DataclassInstance, *, exclude: Sequence[str] | None = None):
    exclude_set = set(exclude or ())

    for field in fields(obj):
        if field.name in exclude_set:
            continue

        if not field.init:
            continue

        if field.default_factory is not MISSING:
            default = field.default_factory()
        else:
            default = field.default

        if default is MISSING:
            continue

        setattr(obj, field.name, field.default)
