# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Pydantic helpers."""

from typing import Annotated, Any

import pydantic
from pydantic_core import core_schema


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
