# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# NOTE: At the moment this just tests the workflow runner and not the actual actions. Those are exercised in detail
# via the application integration tests.

from __future__ import annotations

from dataclasses import dataclass
from typing import override

import pytest

from .preflight_workflow import IActions, InvalidAnswerError, PreflightWorkflow, PreflightWorkflowRunner, PromptMessage


@dataclass
class ActionsStub(IActions):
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
    actions = ActionsStub()
    workflow = PreflightWorkflow(prompt_fn=runner.prompt, actions=actions)

    assert workflow.state == "not_started"

    runner.start(workflow)
    request.addfinalizer(runner.cancel)

    assert workflow.state == "running"

    runner.assert_prompt(PromptMessage.ask_visual_home, ("yes", "skip", ...))
    runner.answer_prompt("skip")
    runner.assert_prompt(PromptMessage.ask_check_nozzle_offsets, ("yes", "skip", ...))

    with pytest.raises(InvalidAnswerError):
        runner.answer_prompt("invalid")

    runner.answer_prompt("cancel")
    assert runner.is_cancelled()
    assert not runner.is_complete()
