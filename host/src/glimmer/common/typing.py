# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import types
import typing

# This is different from types.GenericAlias, which is only used for *native* collections (`list[str]`),
# the real class is hidden by the typing module for some reason, so we'll cheese it with this.
_GenericAlias = type(typing.List[int])  # noqa: UP006


def get_generic_bases(cls):
    """All base classes of `cls` that are Generic."""
    return (base for base in types.get_original_bases(cls) if isinstance(base, _GenericAlias))


def get_generic_bases_origin_and_args(cls):
    """Pairs of `(base class, generic type args)` for the bases classes of `cls`."""
    for base in get_generic_bases(cls):
        origin = typing.get_origin(base)
        if origin:
            yield origin, typing.get_args(base)


class IntrospectGenericBases:
    """
    A metaclass/mixin that populates a `__generic_bases__` class attribute that allows easy introspection
    of generic base classes and their arguments.


    Example:

    ```
    class Base[T]:
        pass

    class Sub[Base[int]]:
        pass

    Sub.__generic_bases__ # {Base: (int,)}
    """

    __generic_bases__: types.MappingProxyType[type, tuple[typing.Any]] = types.MappingProxyType({})

    def __init_subclass__(cls, **kwargs) -> types.NoneType:
        super().__init_subclass__(**kwargs)
        cls.__generic_bases__ = types.MappingProxyType(dict(get_generic_bases_origin_and_args(cls)))
