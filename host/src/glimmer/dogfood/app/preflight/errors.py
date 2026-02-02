# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations


class PreflightError(RuntimeError):
    pass


class StepNotCurrentError(PreflightError):
    pass


class AlreadyStartedError(PreflightError):
    pass
