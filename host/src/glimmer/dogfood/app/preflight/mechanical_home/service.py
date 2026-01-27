# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app.preflight import check

from .machine import IMachine
from .model import Check, State

type Repository = check.IRepository[Check]
type ExclusiveContext = check.ExclusiveContext[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    check: Final[Repository]
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check | None:
        return self.check.optional()

    def start(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            was_previously_homed = self.machine.is_mechanically_homed()

            check.start(was_previously_homed=was_previously_homed)
            ctx.checkpoint()

            if check.state == State.PREPARING:
                self._prepare_locked(ctx)

            return check

    def prepare(self) -> Check:
        with self.check.exclusive() as ctx:
            return self._prepare_locked(ctx)

    def _prepare_locked(self, ctx: ExclusiveContext) -> Check:
        check = ctx.check
        check.start_preparing()
        ctx.checkpoint()

        self.machine.prepare_for_mechanical_home()
        check.finish_preparing()

        return check

    def home(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check

            if check.state == State.FAILED:
                check = self._prepare_locked(ctx)

            check.start_homing()
            ctx.checkpoint()

            result = self.machine.mechanical_home()

            check.finish_homing(result=result)
            return check

    def confirm(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check
            check.confirm()

        if self.on_done:
            self.on_done()

        return check

    def skip(self) -> Check:
        with self.check.exclusive() as ctx:
            check = ctx.check
            check.skip()

        if self.on_done:
            self.on_done()

        return check
