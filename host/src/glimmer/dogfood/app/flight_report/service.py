# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, override

from ulid import ULID

from glimmer.common.lifespan import SupportsLifespan
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import flight as flightpkg
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import managed_images

from .reporter import Reporter


@dataclass(kw_only=True, slots=True)
class Service(SupportsLifespan):
    root: Path

    calibration: Final[calpkg.Service]
    job: Final[jobpkg.Service]
    images: Final[managed_images.IReader]
    flight: Final[flightpkg.Service]

    reporter: Reporter | None = field(init=False, default=None)
    last_report: Path | None = field(init=False, default=None)

    @override
    def lifespan(self):
        yield
        # Ensures that any pending flight report is saved before exit.
        self.finish()

    def start(self):
        if self.reporter is not None:
            self.finish()

        dest = self.root / f"{ULID()}.flight.zip"

        self.reporter = Reporter(
            destination=dest,
            calibration=self.calibration,
            job=self.job,
            images=self.images,
            flight=self.flight,
        )

    def finish(self):
        if (reporter := self.reporter) is None:
            return

        # TODO: run in scheduler? This may take a minute.
        reporter.finish()

        if isinstance((dest := reporter.destination), Path):
            self.last_report = dest

        self.reporter = None
