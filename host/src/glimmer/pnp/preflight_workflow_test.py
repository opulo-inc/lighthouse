# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import override

from glimmer.common.aio.suspend_resume import SuspendResumeHelper

from .job_config import JobConfig
from .preflight_workflow import IPreflightWorkflowActions, PreflightWorkflow


@dataclass
class ActionsStub(IPreflightWorkflowActions):
    prompt_: SuspendResumeHelper[str, str] = field(default_factory=lambda: SuspendResumeHelper())
    did_visual_home: bool = False
    did_calibrate_nozzle_offsets: set[str] = field(default_factory=set)
    did_check_feeders: set[str] = field(default_factory=set)
    did_seek_fiducials: set[tuple[str, str]] = field(default_factory=set)

    @override
    async def prompt(self, message: str, *options: str) -> str:
        return await self.prompt_.suspend(message)

    @override
    async def visual_home(self):
        self.did_visual_home = True

    @override
    async def calibrate_nozzle_offset(self, nozzle: str):
        self.did_calibrate_nozzle_offsets.add(nozzle)

    @override
    async def calibrate_fiducial(self, board: str, reference: str):
        self.did_seek_fiducials.add((board, reference))


def test_preflight_workflow_do_nothing():
    job_config = JobConfig()
    actions = ActionsStub()

    workflow = PreflightWorkflow(job_config=job_config, actions=actions)

    prompt = actions.prompt_
    prompt.create_task(workflow.run())

    assert workflow.state == "not_started"

    assert next(prompt) == "Check visual home?"
    prompt.resume("skip")

    assert next(prompt) == "Check nozzle offsets?"
    prompt.resume("skip")

    assert next(prompt) == "Check feeders?"
    prompt.resume("skip")

    assert next(prompt) == "Check board poses?"
    prompt.resume("skip")

    prompt.run_until_end()

    assert not actions.did_visual_home
    assert not actions.did_calibrate_nozzle_offsets
    assert not actions.did_seek_fiducials
    assert not actions.did_check_feeders


def test_preflight_workflow_check_visual_home():
    loop = asyncio.new_event_loop()
    job_config = JobConfig()
    actions = ActionsStub()
    prompt = actions.prompt_
    workflow = PreflightWorkflow(job_config=job_config, actions=actions)
    task = loop.create_task(workflow.run())
    prompt.task = task

    assert next(prompt) == "Check visual home?"
    prompt.resume(value="yes")

    assert next(prompt) == "Did visual home succeed?"
    prompt.resume(value="yes")

    assert actions.did_visual_home is True

    prompt.cancel()
