# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.common.geometry.vec3 import Vec3Like

from .job_config import JobConfig
from .preflight_workflow import IPreflightWorkflowActions, PreflightWorkflow, PreflightWorkflowRunner


@dataclass
class ActionsStub(IPreflightWorkflowActions):
    runner_: PreflightWorkflowRunner
    did_mechanical_home: bool = False
    did_visual_home: bool = False
    did_calibrate_nozzle_offsets: set[str] = field(default_factory=set)
    feeder_present: set[str] = field(default_factory=set)
    feeder_pick_xyz: dict[str, Vec3Like] = field(default_factory=dict)
    did_check_feeder_present: set[str] = field(default_factory=set)
    did_check_feeder_pick_xyz: set[str] = field(default_factory=set)
    did_move_to_feeder_pick_xyz: set[str] = field(default_factory=set)
    did_save_feeder_pick_xyz: set[str] = field(default_factory=set)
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

    @override
    def check_feeder_present(self, feeder_name: str) -> bool:
        self.did_check_feeder_present.add(feeder_name)
        return feeder_name in self.feeder_present

    @override
    def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool:
        self.did_check_feeder_pick_xyz.add(feeder_name)
        return feeder_name in self.feeder_pick_xyz

    @override
    def move_to_feeder_pick_xyz(self, feeder_name: str):
        self.did_move_to_feeder_pick_xyz.add(feeder_name)

    @override
    def save_feeder_pick_xyz(self, feeder_name: str):
        self.did_save_feeder_pick_xyz.add(feeder_name)
        self.feeder_pick_xyz[feeder_name] = (42, 42, 42)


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
    assert not actions.did_check_feeder_present
    assert not actions.did_check_feeder_pick_xyz
    assert not actions.did_move_to_feeder_pick_xyz
    assert not actions.did_save_feeder_pick_xyz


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
