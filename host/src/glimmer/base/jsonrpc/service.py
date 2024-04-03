# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
A high-level helper for defining JSON-RPC methods using classes and methods.
This isn't part of the JSON-RPC spec, but rather just Python-focused syntactic
sugar.
"""

import inspect
from collections.abc import Callable
from typing import Any


def service(name: str | None = None):
    def _service[T: type](cls: T) -> T:
        nonlocal name
        if name is None:
            name = cls.__name__.lower()

        cls._rpc_service_name = name

        return cls

    return _service


def method(name: str | None = None):
    def _method[T: Callable[..., Any]](fn: T) -> T:
        nonlocal name
        if name is None:
            name = fn.__name__

        setattr(fn, "_rpc_method_name", name)  # noqa: B010

        return fn

    return _method


def service_name(svc: Any) -> str:
    service_name = getattr(svc, "_rpc_service_name", None)
    if service_name is None:
        msg = f"Class {service.__class__} must be decorated with @service"
        raise TypeError(msg)
    return service_name


def service_methods(service: Any):
    for _, fn in inspect.getmembers_static(service, predicate=inspect.ismethod):
        method_name = getattr(fn, "_rpc_method_name", None)

        if not method_name:
            continue

        yield (method_name, fn)
