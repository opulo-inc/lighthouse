# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from loglady import Logger

from glimmer.common import logging
from glimmer.common.canvas2d.types import SupportsToImage
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2
from glimmer.dogfood.core.activity import INamedActivityManager, UnsetActivityManager
from glimmer.dogfood.models import Config, ILumen, JobReport, PhotonFeeders
from glimmer.pnp.board_pose import BoardPose


@dataclass(kw_only=True)
class ActivityContext:
    lumen: ILumen
    config: Config
    activity_manager: INamedActivityManager = field(repr=False, default_factory=UnsetActivityManager)

    job_report: JobReport = field(init=False, repr=False)
    feeders: PhotonFeeders = field(init=False)
    on_state_changed: Emitter = field(init=False, repr=False, default_factory=Emitter)

    # TODO: Consider moving these to a `Job` class or something.
    fiducial_measurements: dict[str, dict[str, tuple[Vec2, Vec2]]] = field(
        default_factory=lambda: defaultdict(dict), init=False
    )
    board_poses: dict[str, BoardPose] = field(default_factory=dict, init=False)

    log: Logger = field(default_factory=lambda: logging.bind(prefix="activity"), init=False, repr=False)

    def __post_init__(self):
        self.job_report = JobReport(config=self.config)
        self.feeders = PhotonFeeders(photonio=self.lumen.machineio.photonio())
        self.lumen.pnp.on_state_changed(lambda _: self.on_state_changed.fire())

    @classmethod
    def create_from_config_path(cls, *, lumen: ILumen, config_path: Path | str | None = None) -> ActivityContext:
        config = Config.create_from_config_path(config_path=config_path)
        return cls(lumen=lumen, config=config)

    # TODO: These methods might make more sense in a `Job` class or a service.
    def initialize_feeders(self) -> None:
        self.feeders.create_feeders(self.config.feeders)
        self.feeders.initialize_feeders()

    def get_boards_and_fiducials_to_check(self) -> Mapping[str, Sequence[str]]:
        board_configs = self.config.job.enabled_boards()
        board_poses = self.board_poses
        return {
            board.name: [fiducial.reference for fiducial in board.fiducials.values() if fiducial.is_enabled]
            for board in board_configs.values()
            if board.is_enabled and board.name not in board_poses
        }

    def set_vision_snapshot(self, snapshot: SupportsToImage):
        self.lumen.cameraio.set_vision_snapshot(snapshot.to_image())
