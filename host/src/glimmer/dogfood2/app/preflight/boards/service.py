# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood2.app.preflight import fiducial
from glimmer.dogfood2.app.preflight.common.check_repository import ICheckRepository

from .model import BoardCheck, Check


@dataclass(kw_only=True, slots=True)
class Service:
    repository: Final[ICheckRepository[Check]]
    machine: Final[fiducial.IMachine]

    def start(self):
        check = self.repository.get()
        check.start_checking_boards()
        self.repository.save()

    @property
    def current_board(self) -> BoardService | None:
        check = self.repository.get()
        if not check.is_checking_boards:
            return None

        board_check = check.current_board

        if board_check is None:
            return None

        service = BoardService(
            repository=self.repository,
            check=board_check,
            machine=self.machine,
        )

        return service

    def skip(self):
        check = self.repository.get()
        check.skip()
        self.repository.save()

    def confirm(self):
        check = self.repository.get()
        check.confirm()
        self.repository.save()

    def cancel(self):
        check = self.repository.get()
        check.cancel()
        self.repository.save()


@dataclass(kw_only=True, slots=True)
class BoardService:
    repository: Final[ICheckRepository[Check]]
    check: Final[BoardCheck]
    machine: Final[fiducial.IMachine]

    def start(self):
        self.check.start_checking_fiducials()
        self.repository.save()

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
        self.repository.save()

    def confirm(self):
        self.check.confirm()
        self.repository.save()

    def cancel(self):
        self.check.cancel()
        self.repository.save()
