# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.common.image_publisher import IImagePublisher
from glimmer.dogfood2.app.job.models import Board
from glimmer.dogfood2.app.preflight.check_fiducial import CheckFiducialService, IMachineService

from .model import CheckBoard


@dataclass(kw_only=True, slots=True)
class CheckBoardService(ChangeNotifier):
    check: Final[CheckBoard]
    machine: Final[IMachineService]
    image_publisher: Final[IImagePublisher | None] = None

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @classmethod
    def create(cls, board: Board, *, machine: IMachineService):
        return cls(
            check=CheckBoard(board=board),
            machine=machine,
        )

    @notify_listeners
    def start_checking_fiducials(self):
        self.check.start_checking_fiducials()

    @property
    def current_check_fiducial_service(self) -> CheckFiducialService | None:
        check = self.check

        if not check.is_checking_fiducials:
            return None

        fid_check = check.current_check_fiducial

        if fid_check is None:
            return None

        service = CheckFiducialService(
            check=fid_check,
            machine=self.machine,
            image_publisher=self.image_publisher,
        )

        return service

    def skip(self):
        self.check.skip()

    def confirm(self):
        self.check.confirm()

    def cancel(self):
        self.check.cancel()
