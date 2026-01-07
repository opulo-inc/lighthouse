# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.jsonrpc import Router

from .marks import controller_marker, method_marker


def register_controller(controller: object, router: Router):
    marker = controller_marker.get(controller.__class__)
    if marker:
        prefix = marker.kwargs.get("prefix")
    else:
        prefix = None

    for name, method, mark in method_marker.methods(controller):
        rpc_method_name = mark.kwargs.get("name", name)
        full_rpc_name = ".".join(filter(None, (prefix, rpc_method_name)))
        router.register_function(method, full_rpc_name)
