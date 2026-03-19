# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from unittest import mock

import pytest
from loglady import CapturedException

from glimmer.common.threading import promise

from .gcodeio import NotConnectedError
from .serial_gcodeio import SerialGCodeIO
from .serialio import SerialTextIOStub


def test_initial_state():
    gcodeio = SerialGCodeIO()

    assert not gcodeio.state().connected
    assert gcodeio.state().port is None
    assert gcodeio.state().error is None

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

    gcodeio.connect_to_io(serialio)

    assert gcodeio.state().connected
    assert gcodeio.state().port == "stub"
    assert gcodeio.state().error is None
    connected_callback.assert_called_once_with("stub")
    disconnected_callback.assert_not_called()

    p1 = gcodeio.send("hello")
    serialio.wait_for_writer()
    serialio.responses.put("world")
    serialio.responses.put("ok")

    assert p1.result() == "world"

    gcodeio.disconnect()
    assert not gcodeio.state().connected
    assert gcodeio.state().error is None
    disconnected_callback.assert_called_with(None)


def test_gcodeio_reconnect():
    connected_callback = mock.Mock()
    disconnected_callback = mock.Mock()

    gcodeio = SerialGCodeIO()
    gcodeio.on_connected(connected_callback)
    gcodeio.on_disconnected(disconnected_callback)

    serial1 = SerialTextIOStub("1")
    serial2 = SerialTextIOStub("2")

    gcodeio.connect_to_io(serial1)

    assert gcodeio.state().connected
    assert gcodeio.state().port == "1"
    assert gcodeio.state().error is None
    connected_callback.assert_called_once_with("1")

    # Connect to new port while already connected.
    connected_callback.reset_mock()

    gcodeio.connect_to_io(serial2)

    assert gcodeio.state().connected
    assert gcodeio.state().port == "2"
    assert gcodeio.state().error is None
    connected_callback.assert_called_once_with("2")
    disconnected_callback.assert_called_once_with(None)

    gcodeio.disconnect()


def test_gcodeio_error():
    disconnected_callback = mock.Mock()

    serialio = SerialTextIOStub()
    gcodeio = SerialGCodeIO()
    gcodeio.connect_to_io(serialio)
    gcodeio.on_disconnected(disconnected_callback)

    p1 = gcodeio.send("G0")
    serialio.wait_for_writer()
    serialio.responses.put(OSError("simulated read error"))

    with pytest.raises(promise.CancelledError):
        _ = p1.result()

    assert not gcodeio.state().connected
    assert gcodeio.state().error is not None

    disconnected_callback.assert_called_once()
    err = disconnected_callback.call_args[0][0]
    assert isinstance(err, OSError)

    captured = gcodeio.state().error
    assert isinstance(captured, CapturedException)
    assert "read error" in captured.string
