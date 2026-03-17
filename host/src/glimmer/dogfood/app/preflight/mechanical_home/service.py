# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.common.datastore import IDatastore

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    store: Final[IDatastore]
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        with self.store.reader() as s:
            return s.get(Check)

    def start(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            was_previously_homed = self.machine.is_mechanically_homed()

            check.start(was_previously_homed=was_previously_homed)
            s.save(check)

            if check.state == State.PREPARING:
                self.prepare()

            return check

    def prepare(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.start_preparing()
            s.save(check)

            self.machine.prepare_for_mechanical_home()
            check.finish_preparing()
            s.save(check)

            return check

    def home(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)

            if check.state == State.FAILED:
                check = self.prepare()

            check.start_homing()
            s.save(check)

            result = self.machine.mechanical_home()

            check.finish_homing(result=result)
            s.save(check)

            return check

    def confirm(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.confirm()
            s.save(check)

        if self.on_done:
            self.on_done()

        return check

    def skip(self) -> Check:
        with self.store.writer() as s:
            check = s.get(Check)
            check.skip()
            s.save(check)

        if self.on_done:
            self.on_done()

        return check
