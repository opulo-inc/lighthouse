# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from .actions import action, ishandleraction
from .runner import Runner


@dataclass
class WorkflowState:
    started: bool = False
    finished: bool = False
    count: int = 0
    should_error: bool = False
    prompt_message: str = "default message"
    prompt_response: bool | None = None


@dataclass
class Model:
    state: WorkflowState = field(default_factory=WorkflowState)

    def set_started(self) -> None:
        self.state.started = True

    def set_finished(self) -> None:
        self.state.finished = True

    @action
    def increment_count(self) -> int:
        self.state.count += 1
        result = self.state.count
        return result

    async def should_exit(self) -> bool:
        return await self.prompt(message="Should exit?")

    @action
    def prompt(self, message: str):
        self.state.prompt_message = message
        yield
        assert self.state.prompt_response is not None, "expected prompt response to be set"
        return self.state.prompt_response

    @action
    def progress(self, *, message: str):
        self.state.prompt_message = message
        yield

    async def should_error(self) -> bool:
        return self.state.should_error


async def example_workflow(model: Model) -> None:
    model.set_started()

    while not await model.should_exit():
        await model.increment_count()

        if await model.should_error():
            raise RuntimeError()

    model.set_finished()


@dataclass
class ExampleWorkflow:
    model: Model

    async def run(self) -> None:
        await example_workflow(self.model)

    __call__ = run


def test_example_workflow(request):
    model = Model()
    workflow = ExampleWorkflow(model)
    runner = Runner(workflow)
    request.addfinalizer(runner.cancel)

    assert not model.state.started

    action = runner.start()
    assert model.state.started

    assert ishandleraction(action, name="prompt:enter")
    assert model.state.prompt_message == "default message"

    action = runner.continue_once()
    assert ishandleraction(action, name="prompt:suspend")

    assert model.state.prompt_message == "Should exit?"
    model.state.prompt_response = False

    action = runner.continue_once()
    assert ishandleraction(action, name="prompt:exit")

    action = runner.continue_once()
    assert ishandleraction(action, name="increment_count:enter")
    action = runner.continue_once()
    assert ishandleraction(action, name="increment_count:suspend")
    action = runner.continue_once()
    assert ishandleraction(action, name="increment_count:exit")

    action = runner.continue_once()
    assert ishandleraction(action, name="prompt:enter")
    action = runner.continue_once()
    assert ishandleraction(action, name="prompt:suspend")
    model.state.prompt_response = True
    action = runner.continue_once()
    assert ishandleraction(action, name="prompt:exit")

    assert runner.step(action.continue_event) is None, "should be done"
