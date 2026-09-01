# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import os
import subprocess
from collections.abc import Sequence
from pathlib import Path

import loglady
import pytest

from glimmer.common import resources
from glimmer.common.result import is_ok
from glimmer.common.timeout import Timeout

from .ustreamer import Config, Driver

# NOTE: Due to not wanting to use real hardware for this test, we don't use the real ustreamer binary to test this.
# Therefore, it doesn't test lower than the subprocess logic, but that is the "boundary" between this and ustreamer
# itself.


@pytest.fixture
def wait_for_stub(tmp_path: Path):
    # Waits for the stub to create the pid file, which it does once it's started. It's a good way to externally
    # observe that the process has started.
    pid_path = tmp_path / "ustreamer-stub.pid"

    pid_path.unlink(missing_ok=True)

    os.environ["USTREAMER_STUB_PID_FILE"] = str(pid_path)

    def wait_pid():
        to = Timeout(3)
        while not pid_path.exists():
            to.sleep(0.001)

    try:
        yield wait_pid
    finally:
        pid_path.unlink(missing_ok=True)


@pytest.fixture
def stub_path(wait_for_stub):
    path = resources.path("ustreamer-stub")
    path.chmod(0o755)

    return path


def test_ustreamer_bin(stub_path: str):
    # simple test just to make sure the stub is working.
    result = subprocess.run([stub_path, "--device", "/stub/exit-0"], capture_output=True, text=True, check=True)
    assert result.returncode == 0
    assert "ustreamer-stub running" in result.stdout
    assert "exiting immediately" in result.stdout


def test_start_and_stop(stub_path: str, wait_for_stub):
    config = Config(device="/stub/normal", port=1234, ustreamer_path=stub_path)
    driver = Driver(name="test", config=config)

    # Start the stream
    result = driver.start_stream()
    assert is_ok(result)

    # Wait for the process to start
    wait_for_stub()

    # Stop the stream
    driver.stop_stream()

    # Check logs
    logs = driver.log_path.read_text()
    assert "interrupt" in logs


def test_early_exit(stub_path: str, wait_for_stub, loglady_capture: Sequence[loglady.Record]):
    # NOTE: Presently this just tests that nothing awful happens if the process exits early and that logs are generated,
    # in the future it might make sense to retry streaming and so on, but that's out of scope for now.

    config = Config(device="/stub/exit-1", port=1234, ustreamer_path=stub_path)
    driver = Driver(name="test", config=config)

    result = driver.start_stream()

    # The process should still start without issue.
    assert is_ok(result)

    # Wait for the process to start and exit
    wait_for_stub()

    # Check logs for the early exit
    to = Timeout(3)
    while True:
        logs = driver.log_path.read_text()
        if "exiting immediately with code 1" in logs:
            break
        to.sleep(0.001)

    # We do this with a timeout and loop since it can take a moment for the worker thread to notice that the process
    # exited.
    to = Timeout(3)
    while True:
        if find_in_loglady(loglady_capture, "ustreamer process exited unexpectedly with 1"):
            break
        to.sleep(0.001)


def test_snapshot(stub_path: str, wait_for_stub):
    config = Config(device="/stub/stream", port=1234, ustreamer_path=stub_path)
    driver = Driver(name="test", config=config)

    result = driver.start_stream()
    assert is_ok(result)

    wait_for_stub()

    # Take a snapshot
    snapshot_result = driver.snapshot()
    assert is_ok(snapshot_result)

    driver.stop_stream()


# TODO: This should just be moved to loglady, but it's fine here for now.
def find_in_loglady(loglady_capture: Sequence[loglady.Record], message: str) -> loglady.Record | None:
    for record in loglady_capture:
        if record.message == message:
            return record

    return None
