# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

import pytest

from ._workflow import IWorkflow, WorkflowRunner, suspend


@dataclass
class WorkflowStub(IWorkflow):
    count: int = 0
    started: bool = False
    finished: bool = False
    should_exit: bool = False
    should_error: bool = False

    @override
    async def run(self) -> None:
        self.started = True
        while not self.should_exit:
            await suspend()
            self.count += 1

            if self.should_error:
                raise RuntimeError()

        self.finished = True


def test_basics(request):
    workflow = WorkflowStub()
    runner = WorkflowRunner(workflow)
    request.addfinalizer(runner.cancel)

    # Initial state
    assert not runner.done()
    assert not runner.complete()
    assert not runner.cancelled()
    assert not runner.suspended()
    assert not workflow.started
    assert not workflow.finished
    assert workflow.count == 0

    # Advance the workflow - first time it will run until the initial suspend.
    runner.advance()
    assert not runner.done()
    assert not runner.complete()
    assert not runner.cancelled()
    assert runner.suspended()
    assert workflow.started
    assert not workflow.finished
    assert workflow.count == 0

    # Set the exit flag and resume the workflow, it should increase the counter and finish.
    workflow.should_exit = True
    runner.advance()
    assert runner.done()
    assert runner.complete()
    assert not runner.cancelled()
    assert not runner.suspended()
    assert workflow.started
    assert workflow.finished
    assert workflow.count == 1


def test_cancel_before_start():
    workflow = WorkflowStub()
    runner = WorkflowRunner(workflow)

    # Cancel the workflow before it starts
    runner.cancel()
    assert runner.done()
    assert not runner.complete()
    assert runner.cancelled()
    assert not runner.suspended()
    assert not workflow.started
    assert not workflow.finished
    assert workflow.count == 0

    # Cancel again, should not raise an error.
    runner.cancel()


def test_cancel_after_start():
    workflow = WorkflowStub()
    runner = WorkflowRunner(workflow)

    # Start the workflow
    runner.advance()
    assert not runner.done()
    assert not runner.complete()
    assert not runner.cancelled()
    assert runner.suspended()
    assert workflow.started
    assert not workflow.finished
    assert workflow.count == 0

    # Cancel the workflow after it has started
    runner.cancel()
    assert runner.done()
    assert not runner.complete()
    assert runner.cancelled()
    assert not runner.suspended()
    assert workflow.started
    assert not workflow.finished
    assert workflow.count == 0


def test_error(request):
    workflow = WorkflowStub()
    runner = WorkflowRunner(workflow)
    request.addfinalizer(runner.cancel)

    # Start the workflow
    runner.advance()
    assert runner.suspended()
    assert workflow.started

    # Set the error flag and resume the workflow, it should raise an error.
    workflow.should_error = True
    with pytest.raises(RuntimeError):
        runner.advance()

    # The workflow should be done, but not complete.
    assert runner.done()
    assert not runner.complete()
    assert not runner.cancelled()
    assert not runner.suspended()
    assert workflow.started
    assert not workflow.finished
    assert workflow.count == 1


def test_dangling_task():
    workflow = WorkflowStub()
    runner = WorkflowRunner(workflow)
    runner.advance()
    del runner
