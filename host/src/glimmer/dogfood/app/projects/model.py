# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from glimmer.dogfood.app.feeders import Feeder
from glimmer.dogfood.app.job import Job


@dataclass(frozen=True, kw_only=True, slots=True)
class Project:
    """Project holds the job, feeders, and any other data that needs to be persistent across application sessions."""

    job: Job
    feeders: Sequence[Feeder]
