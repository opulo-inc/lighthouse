# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from .actions import action, ishandleraction
from .runner import Runner


@dataclass
class ExampleWorkflowState:
    started: bool = False
    finished: bool = False
    count: int = 0
    should_error: bool = False
    prompt_message: str = "default message"
    prompt_response: bool | None = None


@dataclass
class Model:
    state: ExampleWorkflowState = field(default_factory=ExampleWorkflowState)

    def set_started(self) -> None:
        self.state.started = True

    def set_finished(self) -> None:
        self.state.finished = True

    @action
    def increment_count(self) -> int:
        print("entered increment_count")
        self.state.count += 1
        return self.state.count

    async def should_exit(self) -> bool:
        return await self.prompt(message="Should exit?")

    @action
    def prompt(self, message: str):
        self.state.prompt_message = message
        yield
        assert self.state.prompt_response is not None, "expected prompt response to be set"
        print("prompt response:", self.state.prompt_response)
        return self.state.prompt_response

    @action
    def progress(self, *, message: str):
        self.state.prompt_message = message
        yield

    async def should_error(self) -> bool:
        return self.state.should_error


async def example_workflow(actions: Model) -> None:
    actions.set_started()

    while not await actions.should_exit():
        print("in while loop")
        await actions.increment_count()

        if await actions.should_error():
            raise RuntimeError()

    actions.set_finished()


@dataclass
class ExampleWorkflow:
    model: Model

    async def run(self) -> None:
        await example_workflow(self.model)

    __call__ = run


def test_example_workflow(request):
    actions = Model()
    workflow = ExampleWorkflow(actions)
    runner = Runner(workflow)
    request.addfinalizer(runner.cancel)

    assert not actions.state.started

    action = runner.start()
    assert actions.state.started

    assert ishandleraction(action, name="prompt:enter")
    assert actions.state.prompt_message == "default message"

    action = runner.continue_once()
    assert ishandleraction(action, name="prompt:suspend")

    assert actions.state.prompt_message == "Should exit?"
    actions.state.prompt_response = False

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
    actions.state.prompt_response = True
    action = runner.continue_once()
    assert ishandleraction(action, name="prompt:exit")

    assert runner.step(action.continue_event) is None, "should be done"
