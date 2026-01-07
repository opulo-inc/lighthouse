# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.job.models import Board
from glimmer.dogfood2.app.preflight import board
from glimmer.dogfood2.app.preflight.fiducial import IMachine

from .model import Check


@dataclass(kw_only=True, slots=True)
class Service(ChangeNotifier):
    machine: Final[IMachine]

    check: Final[Check]

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @classmethod
    def create(cls, boards: Iterable[Board], *, machine: IMachine):
        return cls(
            machine=machine,
            check=Check(boards=list(boards)),
        )

    @notify_listeners
    def start(self):
        self.check.start_checking_boards()

    @property
    def current_board(self) -> board.Service | None:
        if not self.check.is_checking_boards:
            return None

        check_board = self.check.current_check_board

        if check_board is None:
            return None

        service = board.Service(
            check=check_board,
            machine=self.machine,
        )

        return service

    def skip(self):
        self.check.skip()

    def confirm(self):
        self.check.confirm()

    def cancel(self):
        self.check.cancel()
