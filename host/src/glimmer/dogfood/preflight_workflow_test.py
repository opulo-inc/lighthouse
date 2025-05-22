# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# NOTE: At the moment this just tests the workflow runner and not the actual actions. Those are exercised in detail
# via the application integration tests.

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from .preflight_workflow import IPreflightWorkflowActions, PreflightWorkflow, PreflightWorkflowRunner


@dataclass
class ActionsStub(IPreflightWorkflowActions):
    runner_: PreflightWorkflowRunner

    @override
    async def prompt(self, message: str, options: tuple[str, ...]) -> str:
        return await self.runner_.prompt(message, options)

    @override
    def mechanical_home(self): ...

    @override
    def visual_home(self): ...

    @override
    def calibrate_nozzle_offset(self, nozzle: str): ...

    @override
    def measure_board_fiducial(self, board_name: str, fiducial_reference: str): ...

    @override
    def save_board_pose(self, board_name: str): ...

    @override
    def check_feeder_present(self, feeder_name: str) -> bool: ...

    @override
    def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool: ...

    @override
    def move_to_feeder_pick_xyz(self, feeder_name: str): ...

    @override
    def save_feeder_pick_xyz(self, feeder_name: str): ...


def test_preflight_workflow_runner(request):
    runner = PreflightWorkflowRunner()
    actions = ActionsStub(runner_=runner)
    workflow = PreflightWorkflow(actions=actions)

    assert workflow.state == "not_started"

    runner.start(workflow)
    request.addfinalizer(runner.cancel)

    assert workflow.state == "running"

    runner.assert_prompt("visual home", ("yes", "skip", ...))
    runner.answer_prompt("skip")
    runner.assert_prompt("nozzle offsets", ("yes", "skip", ...))
    runner.cancel()
