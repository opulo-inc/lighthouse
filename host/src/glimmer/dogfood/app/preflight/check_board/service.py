# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.dogfood.app.job.models import Board
from glimmer.dogfood.app.preflight.check_fiducial import CheckFiducial, CheckFiducialService, IMachineService

from .model import CheckBoard


@dataclass(kw_only=True, slots=True)
class CheckBoardService(ChangeNotifier):
    check: CheckBoard
    machine: IMachineService

    was_skipped: bool = field(init=False, default=False)

    on_check_fiducial_complete: Final[Emitter[CheckFiducial]] = field(init=False, repr=False, default_factory=Emitter)
    """Fired every time a single fiducial check is done"""

    on_complete: Final[Emitter[CheckBoard]] = field(init=False, repr=False, default_factory=Emitter)
    """Fired once the board is done"""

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
        )

        service.on_complete.add_listener(self._handle_check_fiducial_complete)

        return service

    def _handle_check_fiducial_complete(self, check_fiducial: CheckFiducial):
        self.on_check_fiducial_complete.fire(check_fiducial)
        self.notify_listeners()

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)

    @notify_listeners
    def confirm(self):
        self.check.confirm()
        self.on_complete.fire(self.check)
