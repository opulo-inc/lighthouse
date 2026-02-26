# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

import pydantic_core


class InstancePassthroughMeta(type):
    """A metaclass that allows __init__() to accept an existing instance and *return* that same instance without
    unnecessarily creating a new instance. This is very useful for small, immutable classes that can be trivially
    constructed, *especially* vector classes.
    """

    __instance_args: tuple[str, ...] | None

    def __init__(cls, *args, instance_args: tuple[str, ...] | None = None, **kwargs):
        cls.__instance_args = instance_args
        super().__init__(*args, **kwargs)

    @override
    def __new__(
        cls,
        name,
        bases,
        namespace,
        instance_args: tuple[str, ...] | None = None,
        **kwargs,
    ):
        new_class = super().__new__(cls, name, bases, namespace, **kwargs)
        return new_class

    @override
    def __call__(cls, *args, **kwargs):
        instance_args = cls.__instance_args

        if instance_args is None and args:
            a0 = args[0]
            if isinstance(a0, cls):
                return a0

        elif instance_args and kwargs:
            for argname in instance_args:
                kw = kwargs.get(argname)
                if isinstance(kw, cls):
                    return kw

        return super().__call__(*args, **kwargs)


def create_pydantic_vec_schema(dimensions: int):
    return pydantic_core.core_schema.tuple_schema(items_schema=[pydantic_core.core_schema.float_schema()] * dimensions)


def create_pydantic_vec_or_instance_schema(cls: type, dimensions: int):
    return pydantic_core.core_schema.union_schema(
        [
            pydantic_core.core_schema.is_instance_schema(cls),
            create_pydantic_vec_schema(dimensions),
        ]
    )


def create_pydantic_serializer(
    serializer: pydantic_core.core_schema.SerializerFunction,
) -> pydantic_core.SchemaSerializer:
    return pydantic_core.SchemaSerializer(
        schema=pydantic_core.core_schema.any_schema(
            serialization=pydantic_core.core_schema.plain_serializer_function_ser_schema(function=serializer)
        )
    )
