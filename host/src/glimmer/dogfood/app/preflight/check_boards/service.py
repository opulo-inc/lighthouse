# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.dogfood.app.job.models import Board
from glimmer.dogfood.app.preflight.check_board import CheckBoard, CheckBoardService
from glimmer.dogfood.app.preflight.check_fiducial import IMachineService

from .model import CheckBoards


@dataclass(kw_only=True, slots=True)
class CheckBoardsService(ChangeNotifier):
    check: CheckBoards
    machine: IMachineService

    was_skipped: bool = field(init=False, default=False)

    on_check_board_complete: Final[Emitter[CheckBoard]] = field(init=False, repr=False, default_factory=Emitter)
    """Fired every time a single board check is done"""

    on_complete: Final[Emitter[CheckBoards]] = field(init=False, repr=False, default_factory=Emitter)
    """Fired once all boards are done"""

    @classmethod
    def create(cls, boards: Iterable[Board], *, machine: IMachineService):
        return cls(
            check=CheckBoards(boards=list(boards)),
            machine=machine,
        )

    @notify_listeners
    def start_checking_boards(self):
        self.check.start_checking_boards()

    @property
    def current_check_board_service(self) -> CheckBoardService | None:
        check = self.check

        if not check.is_checking_boards:
            return None

        check_board = check.current_check_board

        if check_board is None:
            return None

        service = CheckBoardService(
            check=check_board,
            machine=self.machine,
        )

        service.on_complete.add_listener(self._handle_check_board_complete)

        return service

    def _handle_check_board_complete(self, check_board: CheckBoard):
        self.on_check_board_complete.fire(check_board)
        self.notify_listeners()

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)

    @notify_listeners
    def confirm(self):
        self.check.confirm()
        self.on_complete.fire(self.check)
