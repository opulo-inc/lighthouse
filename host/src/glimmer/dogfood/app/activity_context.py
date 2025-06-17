# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from loglady import Logger

from glimmer.common import logging
from glimmer.common.canvas2d.types import IImageBitmap, SupportsToImage
from glimmer.common.events import Emitter
from glimmer.dogfood.core.activity import INamedActivityManager, UnsetActivityManager
from glimmer.dogfood.models import Config, ILumen, PhotonFeeders
from glimmer.dogfood.models.job import Job


@dataclass(kw_only=True)
class ActivityContext:
    activity_manager: INamedActivityManager = field(repr=False, default_factory=UnsetActivityManager)
    on_state_changed: Emitter = field(init=False, repr=False, default_factory=Emitter)
    log: Logger = field(default_factory=lambda: logging.bind(prefix="activity"), init=False, repr=False)

    job: Job

    lumen: ILumen
    feeders: PhotonFeeders = field(init=False)

    def __post_init__(self):
        self.feeders = PhotonFeeders(photonio=self.lumen.machineio.photonio())
        self.lumen.pnp.on_state_changed(lambda _: self.on_state_changed.fire())

    @classmethod
    def create_from_config_path(cls, *, lumen: ILumen, config_path: Path | str | None = None) -> ActivityContext:
        config = Config.create_from_config_path(config_path=config_path)
        job = Job(config=config)
        return cls(lumen=lumen, job=job)

    # TODO: These methods might make more sense in a `Job` class or a service.
    def initialize_feeders(self) -> None:
        self.feeders.create_feeders(self.job.config.feeders)
        self.feeders.initialize_feeders()

    def set_vision_snapshot(self, snapshot: SupportsToImage | IImageBitmap):
        if isinstance(snapshot, SupportsToImage):
            snapshot = snapshot.to_image()
        self.lumen.cameraio.set_vision_snapshot(snapshot)
