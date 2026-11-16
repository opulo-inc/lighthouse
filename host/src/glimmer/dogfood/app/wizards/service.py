# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.common import wizard as wizardpkg


@dataclass(kw_only=True)
class Service:
    on_changed: Final[Emitter[Service]] = field(default_factory=Emitter)
    on_wizard_done: Final[Emitter[wizardpkg.Wizard]] = field(default_factory=Emitter)

    _current: wizardpkg.Service | None = None
    _previous: wizardpkg.Service | None = None

    @property
    def current(self):
        return self._current

    @property
    def current_name(self) -> str | None:
        if self._current is None:
            return None
        return self._current.get().name

    @property
    def previous(self):
        return self._previous

    def expect_is_current_and_done(self, name: str):
        current = self._current
        w = current.get() if current is not None else None
        w_name = w.name if w is not None else None
        w_state = w.state if w is not None else None
        w_is_done = w.is_done if w is not None else False

        if current is None or w_name != name or not w_is_done:
            msg = f"Expected wizard '{name}' to be done, instead current='{w_name}', state='{w_state}', is_done={w_is_done}"
            raise InvalidStateError(msg)

    @contextmanager
    def mut(self):
        yield self.current
        self.notify()

    def notify(self):
        self.on_changed.emit(self)

    def start(self, wizard: wizardpkg.Service):
        with self.mut() as current:
            if current is not None:
                is_done = current.get().is_done
                is_same = current is wizard

                if is_done:
                    pass
                elif is_same:
                    current.cancel()
                    self.notify()
                else:
                    msg = f"Can not start '{wizard.get().name}' wizard while '{current.get().name}' is active"
                    raise InvalidStateError(msg)

            self._previous = current
            self._current = wizard
            wizard.reset()
            wizard.start()

            wizard.on_changed(self._handle_wizard_changed)
            wizard.on_done(self.on_wizard_done.emit)

    def _handle_wizard_changed(self, wizard: wizardpkg.Wizard):
        if self.current_name == wizard.name:
            self.notify()

    def cancel(self):
        with self.mut() as current:
            if current is None:
                return

            if not current.get().is_done:
                current.cancel()

            self._previous = current
            self._current = None
