# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
import time
from queue import Empty, SimpleQueue
from typing import override

import pytest

from glimmer.base.threading import promise
from glimmer.base.timeout import Timeout
from glimmer.machine import gcode_session
from glimmer.machine.serialio import AbstractSerialTextIO


class SerialIOStub(AbstractSerialTextIO):
    def __init__(self):
        super().__init__()
        self.responses = SimpleQueue()
        self.requests = []
        self.write_event = threading.Condition()
        self._closed = False

    @property
    @override
    def read_timeout(self) -> float:
        return 0.01

    @override
    def cancel_read(self) -> None:
        self.responses.put(None)

    @override
    def close(self):
        self._closed = True

    @property
    @override
    def closed(self):
        return self._closed

    @override
    def readline(self, __size: int = -1) -> str:
        if self.closed:
            raise OSError()
        try:
            resp = self.responses.get(timeout=self.read_timeout)
            if isinstance(resp, Exception):
                raise resp
            return resp  # noqa: TRY300
        except Empty:
            return ""

    @override
    def writeline(self, data: str) -> int:
        if self.closed:
            raise OSError()
        self.requests.append(data)
        with self.write_event:
            self.write_event.notify_all()
        return len(data)

    def wait_for_writer(self):
        with self.write_event:
            _ = self.write_event.wait()


@pytest.fixture()
def session():
    io = SerialIOStub()
    ses = gcode_session.GCodeSession(io)

    ses.start()

    yield ses

    ses.stop()


def test_basics(session):
    # Send a simple command, wait for it to get written, and check that it
    # made it to the IO as expected.
    p1 = session.send("G0 X30")

    session.io.wait_for_writer()
    assert len(session.io.requests) == 1
    assert session.io.requests[0] == "G0 X30"

    # The promise won't be settled until the session reads an "ok" from the
    # io. Check that first, then put an "ok" in the response queue, and check
    # that the promise resolves.
    assert not p1.settled
    session.io.responses.put("ok")
    res = p1.result()
    assert res is not None


def test_response_text(session):
    # Check that any time sent after the command is collected and returned.
    p1 = session.send("M114")
    session.io.wait_for_writer()

    position_report = "X:0.00 Y:127.00 Z:145.00 E:0.00 Count X: 0 Y:10160 Z:116000"
    session.io.responses.put(position_report)
    session.io.responses.put("ok")

    result = p1.result()

    assert result == position_report


def test_one_command_at_a_time(session):
    # Check that only one command is sent to the io at a time.
    p1 = session.send("G0 X30")
    p2 = session.send("M114")

    # There should only have been a single command written, it shouldn't
    # write the second one yet.
    session.io.wait_for_writer()
    assert len(session.io.requests) == 1
    assert session.io.requests[0] == "G0 X30"

    # Acknowledge the first command, this should allow the second one to
    # go through.
    session.io.responses.put("ok")
    session.io.wait_for_writer()
    assert len(session.io.requests) == 2
    assert session.io.requests[1] == "M114"
    session.io.responses.put("ok")

    # Both promises should now be resolved.
    assert p1.result() is not None
    assert p2.result() is not None


def test_invalid_command(session):
    # Invalid gcode is non-fatal- it should reject the command's promise, but
    # not stop the whole session.
    p1 = session.send("blah blah")
    session.io.wait_for_writer()
    session.io.responses.put('echo:Unknown command: "blah blah"')
    session.io.responses.put("ok")

    with pytest.raises(gcode_session.CommandError, match="Unknown command"):
        print(p1.result())

    assert not session.stopped


def test_command_error(session):
    # Command errors are non-fatal
    p1 = session.send("G3 X1 Y1")
    session.io.wait_for_writer()
    session.io.responses.put("Error:G2/G3 bad parameters")
    session.io.responses.put("ok")

    with pytest.raises(gcode_session.CommandError, match="bad parameters"):
        print(p1.result())

    assert not session.stopped


def test_fatal_error(session):
    p1 = session.send("G0")
    session.io.wait_for_writer()
    session.io.responses.put("Error:Printer halted. kill() called!")

    with pytest.raises(promise.CancelledError):
        p1.result()

    assert session.stopped
    assert isinstance(session.error, gcode_session.FatalError)


def test_serial_error(session):
    p1 = session.send("G0")
    session.io.wait_for_writer()
    session.io.responses.put(OSError("simulated read error"))

    with pytest.raises(promise.CancelledError):
        p1.result()

    assert session.stopped
    assert isinstance(session.error, OSError)
    assert "read error" in session.error.args[0]


def test_fatal_error_cleanup(session):
    # Check that the session cancels *all* outstanding commands when a fatal
    # error is encountered.

    p1 = session.send("G0")
    p2 = session.send("G1")
    p3 = session.send("G2")

    # Let the first one get sent, so it's popped off the queue.
    session.io.wait_for_writer()
    session.io.responses.put("Error:Printer halted. kill() called!")

    for p in (p1, p2, p3):
        with pytest.raises(promise.CancelledError):
            p.result()

    # Only one request should've actually been sent.
    assert len(session.io.requests) == 1
    assert session.stopped
    assert isinstance(session.error, gcode_session.FatalError)
    assert "kill" in session.error.args[0]

    # Trying to send a command now should immediately cancel the promise.
    p4 = session.send("G3")
    with pytest.raises(promise.CancelledError, match="closed"):
        p4.result()


def test_busy_reset(session):
    # Check that the reply timeout gets reset properly as long as the machine
    # sends "busy" messages.
    session._reply_timeout = Timeout(0.1)

    p1 = session.send("G0")
    session.io.wait_for_writer()

    for _ in range(3):
        time.sleep(0.05)
        session.io.responses.put("echo:busy: processing")
    session.io.responses.put("ok")

    assert p1.result() == ""


def test_reply_timeout(session):
    # Check that the reply timeout causes a fatal error.
    session._reply_timeout = Timeout(0.01)

    p1 = session.send("G0")
    session.io.wait_for_writer()

    with pytest.raises(promise.CancelledError):
        p1.result()

    assert session.stopped
    assert isinstance(session.error, gcode_session.FatalError)
    assert "timeout" in session.error.args[0]
