# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, override

from ulid import ULID

from glimmer.common import logging
from glimmer.common.lifespan import SupportsLifespan
from glimmer.dogfood.app import flight as flightpkg
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg

from ._prune import prune
from .reporter import Reporter


@dataclass(kw_only=True, slots=True)
class Service(SupportsLifespan):
    root: Path

    retain: int = field(init=False, default=5)

    settings: Final[settingspkg.Service]
    job: Final[jobpkg.Service]
    images: Final[managed_images.IReader]
    flight: Final[flightpkg.Service]

    reporter: Reporter | None = field(init=False, default=None)
    last_report: Path | None = field(init=False, default=None)

    log: Final[logging.Logger] = field(init=False, repr=False, default=logging.named("flight_report"))

    @override
    def lifespan(self):
        # Run prune at startup to free up any space just in case prune wasn't able to run previously.
        self.prune()

        yield

        # Ensures that any pending flight report is saved before exit.
        self.finish()

    def start(self):
        if self.reporter is not None:
            self.finish()

        dest = self.root / f"{ULID()}.flight.zip"

        self.reporter = Reporter(
            destination=dest,
            settings=self.settings,
            job=self.job,
            images=self.images,
            flight=self.flight,
        )

    def finish(self):
        if (reporter := self.reporter) is None:
            return

        # TODO: Both prune() and finish() are blocking and perform several file and archive operations that can block
        # the host. Perhaps these should run in a scheduler?
        reporter.finish()

        if isinstance((dest := reporter.destination), Path):
            self.last_report = dest

        self.reporter = None

        self.prune()

    def prune(self):
        """Prunes old flight reports, preventing disk accumulation."""
        match prune(parent=self.root, glob="*.flight.zip", retain=self.retain):
            case None:
                self.log.info(f"did not prune, flight report directory '{self.root}' doesn't exist")
            case 0:
                self.log.info(f"not enough reports to prune from '{self.root}'")
            case int(report_count):
                self.log.success(f"pruned {report_count} reports from '{self.root}'")
