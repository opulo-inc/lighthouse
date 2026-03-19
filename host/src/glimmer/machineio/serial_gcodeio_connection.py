# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation for GCodeIO over Serial"""

import contextlib
import threading
from queue import Empty, SimpleQueue

from glimmer.common import colormaps, logging
from glimmer.common.threading.looping import LoopingThread
from glimmer.common.threading.promise import Promise
from glimmer.common.timeout import Timeout, TimeoutLike

from .gcodeio import CommandError, FatalError
from .serialio import ISerialTextIO


class SerialGCodeIOConnection:
    """A G-code connection manages sending commands and receiving responses over
    a serial port to a Marlin-based device.

    This is a low-level class. You should generally use `SerialGCodeIO`, which
    wraps this class with connect/disconnect logic.

    The serial port should already be open()ed before passing it on to a
    connection. You must call `start()` to kick off the background threads,
    and call `stop()` to shutdown and cleanup the threads.

    All communication happens in two background threads, so none of the methods
    here are blocking. The two threads are used for reading and writing,
    respectively.

    This implementation is tailored to Glimmer's use case and it not suited for
    communicating with other devices using G-code. Specifically, this sends only
    one command at a time to the device. Marlin and most other firmwares
    encourage the host to send multiple commands at a time so that motion does
    not pause between consecutive move commands, but that isn't a concern for
    pick and place machines. Therefore, we can stick to just one command at a
    time and avoid dealing with device flow control and the complexity therein.

    It's also important to note the limitations of G-code as a communication
    method: G-code was designed around the idea that G-code commands would live
    in a *file* and the machine would process the file and execute the commands.
    It wasn't intended for real-time control, as such, there's no standards for
    how different G-code firmwares handle real-time communication. This is
    designed around Marlin, but even within that narrow focus there's a
    surprisingly vast number of behaviors that are difficult to account for.

    That is to say this almost certainly contains bugs. You've been warned.
    """

    def __init__(self, io: ISerialTextIO, *, reply_timeout: TimeoutLike = 5):
        super().__init__()

        self.io = io
        self.name = self.io.name
        self.promise = Promise()

        def log_prefixer(record):
            num = record.context.pop("num", None)

            if not num:
                return

            color = colormaps.wheel(num, step=15)
            record.message = f"[{color}]{num}[/]: {record.message}"

        self._log = logging.named(f"gcode:{self.name}").attach(log_prefixer)

        self._reply_timeout = Timeout.ensure_timeout(reply_timeout)
        self._request_count = 0
        self._stopping = False
        self._lock = threading.Lock()

        self._send_queue = SimpleQueue[tuple[str, Promise] | None]()
        self._reader_thread = LoopingThread(fn=self._reader)
        self._writer_thread = LoopingThread(fn=self._writer)

        self._current_promise = None
        self._current_error = None
        self._collected_lines = []
        self._ok_signal = threading.Condition()

        self._reader_thread.promise.add_settled_callback(self._on_reader_thread_exit)
        self._writer_thread.promise.add_settled_callback(self._on_writer_thread_exit)

        if self.io.read_timeout is None:
            msg = "Serial read timeout must be specified"
            raise RuntimeError(msg)

    def start(self):
        """Start the connection's background threads."""
        self._reader_thread.start()
        self._writer_thread.start()

    def stop(self):
        """Stop the connection and its background threads."""
        if self._stopping:
            return
        self._stopping = True

        self._wake_threads_for_exit()
        self._reader_thread.stop()
        self._writer_thread.stop()

    @property
    def stopped(self):
        """True if the connection has been stopped."""
        return self.promise.settled

    @property
    def error(self) -> Exception | None:
        """The error that caused the connection to stop, if the connection stopped due to an error."""
        return self.promise.error

    def send(self, cmd: str) -> Promise[str]:
        """Queues the given command and returns a promise for the result.

        The promise is resolved when Marlin acknowledges the command. This does
        *not* mean that the action requested by the command has finished. For
        example, a move command (G0) will be acknowledged *before* the physical
        movement is complete. You'd need to use a command like M400 to wait for
        moves to complete.

        For commands that ask Marlin to report values, Marlin will report the
        value before acknowledging the command. That means that promise.result()
        should contain the report. It is possible that Marlin will include
        unrelated sideband information (such as periodic position reports) with
        a reply, so care should be taken when handling replies.
        """
        promise = Promise()

        # Don't queue new commands if the connection has been stopped
        if self.stopped or self._stopping:
            _ = promise.cancel("connection closed")
        else:
            self._send_queue.put((cmd, promise))

        return promise

    def _reader(self):
        # Handles reading and processing a single line from the serial port.
        # Blocks on self.io.read()

        line = self.io.readline().strip()

        if not line:
            return

        self._log.debug(line, icon="🡰")

        linelower: str = line.lower()

        # Happy path - "ok" means the command has been acknowledged, so we can
        # resolve/reject the current command's promise.
        if linelower.startswith("ok"):
            self._handle_ok()
            return

        # Marlin responds with "busy" if it's still executing a long-running
        # command, such as waiting for moves to finish. In this case, reset
        # the reply timeout.
        #
        # Actual strings from Marlin:
        # - echo:busy: processing
        if linelower.startswith(("echo:busy:", "busy:")):
            self._reply_timeout.reset()
            return

        # Marlin's fatal errors call kill() which always replies with
        # "Error:Printer halted. kill() called!" *except* for the watchdog
        # timer kill, which responds with "Error:Watchdog timeout. Reset required."
        # We also treat "printer stopped" as fatal, even though it's technically
        # recoverable.
        #
        # Actual strings from Marlin:
        # - Error:Printer halted. kill() called!
        # - Error:Printer stopped due to errors. Fix the error and use M999 to restart. (Temperature is reset. Set it after restarting)
        if linelower.startswith(("error:printer halted", "error:printer stopped", "error:watchdog")):
            raise FatalError(line)

        # For an unknown command or invalid g-code, Marlin will respond
        # with "echo:Unknown command" followed by an "ok". This is non-fatal
        # for us.
        #
        # Actual strings from Marlin:
        # - echo:Unknown command: "M250"
        if linelower.startswith(("echo:unknown command:", "unknown command:")):
            self._current_error = line
            return

        # Other errors are treated as command errors and are non-fatal as far
        # as the connection is concerned. Marlin also follows these with an "ok".
        # The application might decide to either retry or fail or whatever.
        #
        # Actual strings from Marlin:
        # - Error:G2/G3 bad parameters
        # - Error:!! KILL caused by ...
        # - Error:RX BUF overflow, increase RX_BUFFER_SIZE
        # - Error:Bad i2c request
        if linelower.startswith(("error:",)):
            self._current_error = line
            return

        # If the line didn't start with any of those magic phrases, it's saved
        # to be passed back if/when the "ok" comes in.
        self._collected_lines.append(line)

    def _writer(self):
        # Handles sending a command to the serial port.
        #
        # Blocks on self.io.write(), self._send_queue.get(),
        # and self._ok_signal.wait()
        #
        # Note that even though it's technically possible to send multiple
        # commands to Marlin at a time (since it buffers commands), for our
        # use case it isn't really necessary, so this waits for the previous
        # command to be acknowledged by Marlin before sending a new one.

        # If we've already sent a command but haven't yet gotten an "ok" reply
        # from Marlin, check the reply timeout and error if it's passed.
        if self._current_promise is not None:
            if self._reply_timeout.expired:
                msg = f"reply not received within timeout {self._reply_timeout}"
                raise FatalError(msg)

            # If the timeout hasn't expired, then bail out- we only send one
            # command at a time.
            # Optimization: to avoid needlessly burning CPU cycles, use the
            # ok condition to wait until either the timeout expires *or* the
            # reader thread gets an "ok" message.
            with self._ok_signal:
                _ = self._ok_signal.wait(timeout=max(self._reply_timeout.remaining or 0, 0))
            return

        try:
            item = self._send_queue.get(timeout=1)
        except Empty:
            return

        if item is None:
            return

        cmd, promise = item

        self._log.debug(cmd, icon="🡲", num=self._request_count)

        self._current_promise = promise
        self._current_error = None
        _ = self.io.writeline(cmd)
        self._reply_timeout.reset()
        self._request_count += 1

    def _handle_ok(self):
        # Handles resolving or rejecting the current command's promise.
        # If a non-fatal error occurred, then the promise is rejected with
        # the error message. Otherwise, the promise is resolved with any lines
        # collected since the command was written.

        if self._current_promise is None:
            return

        if self._current_error is None:
            self._current_promise.resolve("\n".join(self._collected_lines))

        else:
            self._log.warning("command failed", err=self._current_error)
            self._current_promise.reject(CommandError(self._current_error))

        self._current_error = None
        self._collected_lines = []
        self._current_promise = None

        with self._ok_signal:
            self._ok_signal.notify_all()

    def _wake_threads_for_exit(self):
        # Sets background thread states so they can exit, then wakes them if
        # they're blocking.
        # This must gracefully handle being called multiple times.
        self._stopping = True

        # Cancelling the promise should ensure that the LoopingThread exits
        # as soon as it loops again.
        if not self._reader_thread.stopped:
            _ = self._reader_thread.promise.cancel()

        if not self._writer_thread.stopped:
            _ = self._writer_thread.promise.cancel()
            # Putting None on the queue should wake the thread if its blocked
            # on queue.get()
            self._send_queue.put(None)
            # Signalling the ok condition should wake the thread if its blocked
            # waiting for a reply timeout.
            with self._ok_signal:
                self._ok_signal.notify_all()

        # Closing I/O should wake the threads if they're blocked on read()
        # write.
        with contextlib.suppress(OSError):
            self.io.close()

    def _on_either_thread_exit(self, p: Promise, which: str):
        # This is called when either of the background threads exit.

        with self._lock:
            if self.promise.settled:
                return

            if self._stopping or p.cancelled:
                self._log.info(f"{which} closed due to stop()")
                _ = self.promise.cancel()
            elif p.rejected:
                self._log.error(f"{which} raised fatal error", err=p.value)
                self.promise.reject(p.value)
            else:
                self._log.info(f"{which} closed due to deus ex machina, i guess?", result=p.value)
                self.promise.resolve(p.value)

        # Shutdown the other thread, if needed.
        self._wake_threads_for_exit()

    def _on_reader_thread_exit(self, p: Promise):
        self._on_either_thread_exit(p, "reader")

    def _on_writer_thread_exit(self, p: Promise):
        self._on_either_thread_exit(p, "writer")

        # If there was a command in process, reject its promise. This must be
        # done because otherwise any threads waiting on the result will never
        # wake.
        if self._current_promise is not None:
            _ = self._current_promise.cancel()
            self._current_promise = None

        # Likewise, cancel any commands left in the queue to wake any threads
        # waiting for their promises.
        self._cancel_pending_commands()

    def _cancel_pending_commands(self):
        count = 0

        while not self._send_queue.empty():
            with contextlib.suppress(Empty):
                item = self._send_queue.get(block=False)
                if item is None:
                    continue
                _, promise = item
                _ = promise.cancel("connection closed")

        if count:
            self._log.debug(f"Cancelled {count} pending commands")
