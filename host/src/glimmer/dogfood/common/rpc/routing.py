# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from types import MethodType

from glimmer.common.jsonrpc import Router

from .marks import controller_marker, method_marker


def register_controller(controller: object, router: Router):
    marker = controller_marker.get(controller.__class__)
    if marker:
        prefix = marker.kwargs.get("prefix")
    else:
        prefix = None

    for name, fn, mark in method_marker.methods(type(controller)):
        method = MethodType(fn, controller)
        name_ = mark.kwargs.get("name", name)
        prefixed_name = ".".join(filter(None, (prefix, name_)))
        router.register_function(method, prefixed_name)
