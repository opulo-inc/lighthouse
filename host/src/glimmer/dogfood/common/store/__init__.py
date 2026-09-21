# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from . import collection, singleton
from .errors import DoesNotExistError, Error

__all__ = [
    "DoesNotExistError",
    "Error",
    "collection",
    "singleton",
]
