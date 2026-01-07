# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.dogfood2.app.preflight.common.check_repository import ICheckRepository

from .model import CheckMechanicalHome


class ICheckMechanicalHomeRepository(ICheckRepository[CheckMechanicalHome], Protocol):
    pass
