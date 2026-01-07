# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.job.models import Board
from glimmer.dogfood2.app.preflight import fiducial

from .model import BoardCheck, Check


@dataclass(kw_only=True, slots=True)
class Service(ChangeNotifier):
    machine: Final[fiducial.IMachine]
    check: Final[Check]

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @notify_listeners
    def start(self):
        self.check.start_checking_boards()

    @property
    def current_board(self) -> BoardService | None:
        if not self.check.is_checking_boards:
            return None

        check_board = self.check.current_board

        if check_board is None:
            return None

        service = BoardService(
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


@dataclass(kw_only=True, slots=True)
class BoardService(ChangeNotifier):
    check: Final[BoardCheck]
    machine: Final[fiducial.IMachine]

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @classmethod
    def create(cls, board: Board, *, machine: fiducial.IMachine):
        return cls(
            check=BoardCheck(board=board),
            machine=machine,
        )

    @notify_listeners
    def start(self):
        self.check.start_checking_fiducials()

    @property
    def current_fiducial(self) -> fiducial.Service | None:
        check = self.check

        if not check.is_checking_fiducials:
            return None

        fid = check.current_fiducial

        if fid is None:
            return None

        service = fiducial.Service(
            check=fid,
            machine=self.machine,
        )

        return service

    def skip(self):
        self.check.skip()

    def confirm(self):
        self.check.confirm()

    def cancel(self):
        self.check.cancel()
