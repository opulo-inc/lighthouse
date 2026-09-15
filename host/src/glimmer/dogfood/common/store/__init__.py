# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from . import singleton
from .datastore import IDatastore
from .errors import DoesNotExistError, Error, InvalidModelError, NotAModelError, NotAValueError

__all__ = [
    "DoesNotExistError",
    "Error",
    "IDatastore",
    "InvalidModelError",
    "NotAModelError",
    "NotAValueError",
    "singleton",
]
