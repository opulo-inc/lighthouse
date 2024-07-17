# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
A high-level helper for defining JSON-RPC methods using classes and methods.
This isn't part of the JSON-RPC spec, but rather just Python-focused syntactic
sugar.
"""

import inspect
from typing import Any

from ._method import MethodFnType


def group(name: str | None = None):
    def _group_decorator[T: type](cls: T) -> T:
        nonlocal name
        if name is None:
            name = cls.__name__.lower()

        cls._rpc_group_name = name

        return cls

    return _group_decorator


def method(name: str | None = None):
    def _method[T: MethodFnType](fn: T) -> T:
        nonlocal name
        if name is None:
            name = fn.__name__

        if fn.__name__.startswith("_"):
            msg = f"Can not expose private method {name}"
            raise ValueError(msg)

        setattr(fn, "_rpc_method_name", name)  # noqa: B010

        return fn

    return _method


def group_name(group: Any) -> str:
    group_name = getattr(group, "_rpc_group_name", None)
    if group_name is None:
        msg = f"Class {group.__class__} must be decorated with @group"
        raise TypeError(msg)
    return group_name


def group_methods(group: Any):
    # Use getmembers_static to avoid invoking property()s
    for fn_name, fn in inspect.getmembers_static(group, predicate=inspect.isfunction):
        if fn_name.startswith("_"):
            continue

        method_name = getattr(fn, "_rpc_method_name", None)

        if not method_name:
            continue

        # Get the bound instance function instead of the class's unbound function.
        inst_fn = getattr(group, fn_name)

        yield (method_name, inst_fn)
