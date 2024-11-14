# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from unittest import mock

import pytest

from glimmer.common.threading import promise
from glimmer.subsystems.machineio.types.gcodeio import NotConnectedError
from glimmer.subsystems.machineio.types.serialio import SerialTextIOStub

from .gcodeio import SerialGCodeIO


def test_initial_state():
    gcodeio = SerialGCodeIO()

    assert not gcodeio.is_connected()
    assert gcodeio.port_name() is None

    with pytest.raises(NotConnectedError):
        gcodeio.send("hello").result()

    # disconnect when not connected shouldn't cause issues.
    gcodeio.disconnect()


def test_connect():
    connected_callback = mock.Mock()
    disconnected_callback = mock.Mock()

    serialio = SerialTextIOStub()
    gcodeio = SerialGCodeIO()
    gcodeio.on_connected(connected_callback)
    gcodeio.on_disconnected(disconnected_callback)

    gcodeio.connect(serialio)

    assert gcodeio.is_connected()
    assert gcodeio.port_name() == "stub"
    connected_callback.assert_called_once_with("stub")
    disconnected_callback.assert_not_called()

    p1 = gcodeio.send("hello")
    serialio.wait_for_writer()
    serialio.responses.put("world")
    serialio.responses.put("ok")

    assert p1.result() == "world"

    gcodeio.disconnect()
    assert not gcodeio.is_connected()
    disconnected_callback.assert_called_with(None)


def test_gcodeio_reconnect():
    connected_callback = mock.Mock()
    disconnected_callback = mock.Mock()

    gcodeio = SerialGCodeIO()
    gcodeio.on_connected(connected_callback)
    gcodeio.on_disconnected(disconnected_callback)

    serial1 = SerialTextIOStub("1")
    serial2 = SerialTextIOStub("2")

    gcodeio.connect(serial1)

    assert gcodeio.is_connected()
    assert gcodeio.port_name() == "1"
    connected_callback.assert_called_once_with("1")

    # Connect to new port while already connected.
    connected_callback.reset_mock()

    gcodeio.connect(serial2)

    assert gcodeio.is_connected()
    assert gcodeio.port_name() == "2"
    connected_callback.assert_called_once_with("2")
    disconnected_callback.assert_called_once_with(None)

    gcodeio.disconnect()


def test_gcodeio_error():
    disconnected_callback = mock.Mock()

    serialio = SerialTextIOStub()
    gcodeio = SerialGCodeIO()
    gcodeio.connect(serialio)
    gcodeio.on_disconnected(disconnected_callback)

    p1 = gcodeio.send("G0")
    serialio.wait_for_writer()
    serialio.responses.put(OSError("simulated read error"))

    with pytest.raises(promise.CancelledError):
        _ = p1.result()

    assert not gcodeio.is_connected()
    disconnected_callback.assert_called_once()
    err = disconnected_callback.call_args[0][0]
    assert isinstance(err, OSError)
    assert "read error" in err.args[0]
