# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time

import pytest

from glimmer.common.threading import promise
from glimmer.common.timeout import Timeout

from .gcodeio import CommandError, FatalError
from .serial_gcodeio_connection import SerialGCodeIOConnection
from .serialio import SerialTextIOStub


@pytest.fixture
def serialio():
    return SerialTextIOStub()


@pytest.fixture
def connection(serialio: SerialTextIOStub):
    connection = SerialGCodeIOConnection(io=serialio)
    connection.start()
    yield connection
    connection.stop()


def test_basics(serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    # Send a simple command, wait for it to get written, and check that it
    # made it to the IO as expected.
    p1 = connection.send("G0 X30")

    serialio.wait_for_writer()
    assert len(serialio.requests) == 1
    assert serialio.requests[0] == "G0 X30"

    # The promise won't be settled until the session reads an "ok" from the
    # io. Check that first, then put an "ok" in the response queue, and check
    # that the promise resolves.
    assert not p1.settled
    serialio.responses.put("ok")
    res = p1.result()
    assert res is not None


def test_response_text(serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    # Check that any time sent after the command is collected and returned.
    p1 = connection.send("M114")
    serialio.wait_for_writer()

    position_report = "X:0.00 Y:127.00 Z:145.00 E:0.00 Count X: 0 Y:10160 Z:116000"
    serialio.responses.put(position_report)
    serialio.responses.put("ok")

    result = p1.result()

    assert result == position_report


def test_one_command_at_a_time(serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    # Check that only one command is sent to the io at a time.
    p1 = connection.send("G0 X30")
    p2 = connection.send("M114")

    # There should only have been a single command written, it shouldn't
    # write the second one yet.
    serialio.wait_for_writer()
    assert len(serialio.requests) == 1
    assert serialio.requests[0] == "G0 X30"

    # Acknowledge the first command, this should allow the second one to
    # go through.
    serialio.responses.put("ok")
    serialio.wait_for_writer()
    assert len(serialio.requests) == 2
    assert serialio.requests[1] == "M114"
    serialio.responses.put("ok")

    # Both promises should now be resolved.
    assert p1.result() is not None
    assert p2.result() is not None


def test_invalid_command(serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    # Invalid gcode is non-fatal- it should reject the command's promise, but
    # not stop the whole session.
    p1 = connection.send("blah blah")
    serialio.wait_for_writer()
    serialio.responses.put('echo:Unknown command: "blah blah"')
    serialio.responses.put("ok")

    with pytest.raises(CommandError, match="Unknown command"):
        print(p1.result())

    assert not connection.stopped


def test_command_error(serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    # Command errors are non-fatal
    p1 = connection.send("G3 X1 Y1")
    serialio.wait_for_writer()
    serialio.responses.put("Error:G2/G3 bad parameters")
    serialio.responses.put("ok")

    with pytest.raises(CommandError, match="bad parameters"):
        print(p1.result())

    assert not connection.stopped


def test_fatal_error(serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    p1 = connection.send("G0")
    serialio.wait_for_writer()
    serialio.responses.put("Error:Printer halted. kill() called!")

    with pytest.raises(promise.CancelledError):
        _ = p1.result()

    assert connection.stopped
    assert isinstance(connection.error, FatalError)


def test_serial_error(serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    p1 = connection.send("G0")
    serialio.wait_for_writer()
    serialio.responses.put(OSError("simulated read error"))

    with pytest.raises(promise.CancelledError):
        _ = p1.result()

    assert connection.stopped
    assert isinstance(connection.error, OSError)
    assert "read error" in connection.error.args[0]


def test_fatal_error_cleanup(serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    # Check that the session cancels *all* outstanding commands when a fatal
    # error is encountered.

    p1 = connection.send("G0")
    p2 = connection.send("G1")
    p3 = connection.send("G2")

    # Let the first one get sent, so it's popped off the queue.
    serialio.wait_for_writer()
    serialio.responses.put("Error:Printer halted. kill() called!")

    for p in (p1, p2, p3):
        with pytest.raises(promise.CancelledError):
            _ = p.result()

    # Only one request should've actually been sent.
    assert len(serialio.requests) == 1
    assert connection.stopped
    assert isinstance(connection.error, FatalError)
    assert "kill" in connection.error.args[0]

    # Trying to send a command now should immediately cancel the promise.
    p4 = connection.send("G3")
    with pytest.raises(promise.CancelledError, match="closed"):
        _ = p4.result()


def test_busy_reset(time_stub, serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    # Check that the reply timeout gets reset properly as long as the machine
    # sends "busy" messages.
    connection._reply_timeout = Timeout(0.1)  # pyright: ignore [reportPrivateUsage]

    p1 = connection.send("G0")
    serialio.wait_for_writer()

    for _ in range(3):
        time.sleep(0.05)  # Wait less than the timeout
        serialio.responses.put("echo:busy: processing")

    serialio.responses.put("ok")

    assert p1.result() == ""


def test_reply_timeout(time_stub, serialio: SerialTextIOStub, connection: SerialGCodeIOConnection):
    # Check that the reply timeout causes a fatal error.
    connection._reply_timeout = Timeout(0.01)  # pyright: ignore [reportPrivateUsage]

    p1 = connection.send("G0")
    serialio.wait_for_writer()

    time.sleep(1)  # Wait longer than the timeout

    with pytest.raises(promise.CancelledError):
        _ = p1.result()

    assert connection.stopped
    assert isinstance(connection.error, FatalError)
    assert "timeout" in connection.error.args[0]
