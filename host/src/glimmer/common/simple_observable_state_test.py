# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from unittest.mock import Mock

import pydantic

from .simple_observable_state import SimpleObservableState


class ExampleState(pydantic.BaseModel):
    a: int = 1
    b: dict[str, str] = pydantic.Field(default_factory=dict)


def test_get_set():
    state = SimpleObservableState(ExampleState())

    assert state.get().a == 1
    assert state.get().b == dict()

    state.set(ExampleState(a=2, b=dict(three="four")))
    assert state.get().a == 2
    assert state.get().b == dict(three="four")


def test_update():
    callback = Mock()
    state = SimpleObservableState(ExampleState(b=dict(three="four")))
    state.on_changed(callback)

    state.update(a=42)

    result = state.get()
    assert result.a == 42
    assert result.b == dict(three="four")
    callback.assert_called_once_with(result)


def test_on_changed():
    callback = Mock()
    state = SimpleObservableState(ExampleState())
    state.on_changed(callback)
    callback.assert_not_called()

    new_value = ExampleState(a=2)
    state.set(new_value)
    callback.assert_called_once_with(new_value)

    callback.reset_mock()
    state.notify_changed()
    callback.assert_called_once_with(new_value)
