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

type Store = check.IStore[Check]
type Session = check.ISession[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    store: Final[Store]
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        return self.store.check()

    def start(self) -> Check:
        with self.store.session() as session:
            check = session.check

            was_previously_homed = self.machine.is_mechanically_homed()

            check.start(was_previously_homed=was_previously_homed)
            session.save_check()

            if check.state == State.PREPARING:
                self._prepare_locked(session)

            return check

    def prepare(self) -> Check:
        with self.store.session() as session:
            return self._prepare_locked(session)

    def _prepare_locked(self, session: Session) -> Check:
        check = session.check
        check.start_preparing()
        session.save_check()

        self.machine.prepare_for_mechanical_home()
        check.finish_preparing()
        session.save_check()

        return check

    def home(self) -> Check:
        with self.store.session() as session:
            check = session.check

            if check.state == State.FAILED:
                check = self._prepare_locked(session)

            check.start_homing()
            session.save_check()

            result = self.machine.mechanical_home()

            check.finish_homing(result=result)
            session.save_check()

            return check

    def confirm(self) -> Check:
        with self.store.session() as session:
            check = session.check
            check.confirm()
            session.save_check()

        if self.on_done:
            self.on_done()

        return check

    def skip(self) -> Check:
        with self.store.session() as session:
            check = session.check
            check.skip()
            session.save_check()

        if self.on_done:
            self.on_done()

        return check
