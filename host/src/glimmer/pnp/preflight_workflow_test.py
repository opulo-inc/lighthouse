# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from .job_config import JobConfig
from .preflight_workflow import IPreflightWorkflowActions, PreflightWorkflow, PreflightWorkflowRunner


@dataclass
class ActionsStub(IPreflightWorkflowActions):
    runner_: PreflightWorkflowRunner
    did_mechanical_home: bool = False
    did_visual_home: bool = False
    did_calibrate_nozzle_offsets: set[str] = field(default_factory=set)
    did_check_feeders: set[str] = field(default_factory=set)
    did_seek_fiducials: set[tuple[str, str]] = field(default_factory=set)

    @override
    async def prompt(self, message: str, options: tuple[str, ...]) -> str:
        return await self.runner_.prompt(message, options)

    @override
    def mechanical_home(self):
        self.did_mechanical_home = True

    @override
    def visual_home(self):
        self.did_visual_home = True

    @override
    def calibrate_nozzle_offset(self, nozzle: str):
        self.did_calibrate_nozzle_offsets.add(nozzle)

    @override
    def calibrate_fiducial(self, board: str, reference: str):
        self.did_seek_fiducials.add((board, reference))


def test_preflight_workflow_do_nothing(request):
    job_config = JobConfig()
    runner = PreflightWorkflowRunner()
    actions = ActionsStub(runner_=runner)
    workflow = PreflightWorkflow(job_config=job_config, actions=actions)

    assert workflow.state == "not_started"

    runner.start(workflow)
    request.addfinalizer(runner.cancel)

    assert workflow.state == "running"

    runner.assert_prompt("visual home", ("yes", "skip", ...))
    runner.answer_prompt("skip")
    runner.assert_prompt("nozzle offsets", ("yes", "skip", ...))
    runner.answer_prompt("skip")
    runner.assert_prompt("feeders", ("yes", "skip", ...))
    runner.answer_prompt("skip")
    runner.assert_prompt("board", ("yes", "skip", ...))
    runner.answer_prompt("skip")

    runner.cancel()

    assert not actions.did_visual_home
    assert not actions.did_calibrate_nozzle_offsets
    assert not actions.did_seek_fiducials
    assert not actions.did_check_feeders


def test_preflight_workflow_check_visual_home(request):
    job_config = JobConfig()
    runner = PreflightWorkflowRunner()
    actions = ActionsStub(runner_=runner)
    workflow = PreflightWorkflow(job_config=job_config, actions=actions)

    runner.start(workflow)
    request.addfinalizer(runner.cancel)

    runner.assert_prompt("visual home", ("yes", "skip", ...))
    runner.answer_prompt("yes")
    runner.assert_prompt("visual home succeed", ("yes", "retry", ...))

    assert actions.did_visual_home is True
