# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override


class InstancePassthroughMeta(type):
    """A metaclass that allows __init__() to accept an existing instance and *return* that same instance without
    unnecessarily creating a new instance. This is very useful for small, immutable classes that can be trivially
    constructed, *especially* vector classes.
    """

    @override
    def __call__(cls, *args, **kwargs):
        if args:
            a0 = args[0]
            if isinstance(a0, cls):
                return a0

        return super().__call__(*args, **kwargs)
