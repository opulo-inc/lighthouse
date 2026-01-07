# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.common.image_publisher import IImagePublisher
from glimmer.dogfood2.app.job.models import Board
from glimmer.dogfood2.app.preflight.check_board import CheckBoardService
from glimmer.dogfood2.app.preflight.check_fiducial import IMachineService

from .model import CheckBoards


@dataclass(kw_only=True, slots=True)
class CheckBoardsService(ChangeNotifier):
    machine: Final[IMachineService]
    image_publisher: Final[IImagePublisher | None] = None

    check: Final[CheckBoards]

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @classmethod
    def create(
        cls,
        boards: Iterable[Board],
        *,
        machine: IMachineService,
        image_publisher: IImagePublisher | None = None,
    ):
        return cls(
            machine=machine,
            image_publisher=image_publisher,
            check=CheckBoards(boards=list(boards)),
        )

    @notify_listeners
    def start_checking_boards(self):
        self.check.start_checking_boards()

    @property
    def current_check_board_service(self) -> CheckBoardService | None:
        if not self.check.is_checking_boards:
            return None

        check_board = self.check.current_check_board

        if check_board is None:
            return None

        service = CheckBoardService(
            check=check_board,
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
