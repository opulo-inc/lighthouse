# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any

type Notify = Callable[[Any], None]
"""The type of the `notify` parameter passed into notifier functions"""

type NotifierFunction = Callable[[Notify], AbstractContextManager[None]]
"""The type of free (non-method) notifier functions"""

type NotifierMethod = Callable[[Any, Notify], AbstractContextManager[None]]
"""The type of notifier methods on controllers"""
