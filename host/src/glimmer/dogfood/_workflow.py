# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for creating and running "workflows".

Workflows in this case are long-running processes that may need to pause and wait for user input or other external
signals before continuing.

There are a myriad of ways to express and implement something like this, and this approach is a little bit cheeky. By
no means is it intended to be the permanent way that we do this, but it's good enough for dogfooding and testing.

The motivating use case for this is the "preflight" workflow- it's a multi-step process that requires operator input on
which checks to run and requires the operator to verify the state of the machine before continuing. In sequential,
imperative pseudo-code, it looks something like this:

```python
def preflight_workflow():
    should_home = ask_operator("home the machine?")
    if should_home:
        home_machine()

    should_calibrate = ask_operator("calibrate the machine?")
    if should_calibrate:
        while True:
            calibrate_machine()
            if ask_operator("is the machine calibrated?"):
                break
    ...
```

A flow like this lends itself well to being expressed as sequential code, but actually implementing it is difficult
because of the need to pause and wait for user input at various points. A common approach is to re-work this into a
state machine or a series of "steps" that can be run one at a time, but for things like this the complexity of the
state machine will quickly outpace the complexity of the workflow itself. It makes it extremely difficult to reason
about the code. For example:

```python
@dataclass
class PreflightWorkflow:
    current_step = "start"
    current_prompt = ""

    def step(self, event: str):
        if self.current_step == "start":
            current_prompt = "home the machine?"
            current_step = "ask_home"
        if self.current_step == "ask_home":
            if event == "yes":
                self.current_step = "home_machine"
                self.current_prompt = ""
            else:
                self.current_step = "ask_calibrate"
                self.current_prompt = "calibrate the machine?"
        if self.current_step == "home_machine" and event == "done":
            self.current_step = "ask_calibrate"
            self.current_prompt = "calibrate the machine?"
        ...
```

Yikes. More sophisticated state machine implementations, like [statecharts], can help with this, but still result in far
more complexity than is necessary for a workflow like this. The goal with this implementation is to keep the "real"
workflow code as close to the pseudo-code as possible, while making affordances for decoupling and testing. To do this,
we need some sort of "runner" to handle executing the workflow and allowing it to pause and wait for events. Using the
runner should work something like this:

```python
workflow = PreflightWorkflow()
runner = WorkflowRunner(workflow)

# Run the workflow until it requires input or an external event to continue.
runner.advance()

# Show the prompt to the user and wait for a response.
print(workflow.current_prompt)  # "home the machine?"
response = input("yes/no: ")

# Continue the workflow with the user's response.
workflow.reply_to_prompt(response)
runner.advance()

...
```

Essentially, the `WorkflowRunner` will run the workflow until it hits an explicit "suspend" point. The workflow is
paused, and when resumed, it'll pick up where it left off. The workflow itself can expose state like `current_prompt`
to tell the controlling code what needs to be done before resuming. This accomplishes a few critical properties of more
sophisticated implementations like statecharts without the complexity of a full state machine:

-   The workflow communicates [actions] to the controlling code before suspending - these are things the workflow needs
    to happen before resuming.
-   The controlling code communicates [events] to the workflow before resuming - these are things that happened while
    the workflow was suspended, like user input, the result of some action, or other external signals.
-   The concept of actions and events allow the workflow to be *decoupled* from the controlling code. The workflow
    expresses *what* needs to happen and *when*, while the controlling code handles the *how*.

Now, for the implementation. Python has a few constructs that could be used to implement this- including threads,
generators, coroutines, and async/await. There's several good examples of using coroutines to implement systems like
this (see the references below), so that's the heart of this approach. In Python, "coroutine" is a bit of an overloaded
term- it can refer to both generator-based coroutines (using `yield`/`yield from`) and `async`/`await`-based coroutines
- in fact, `async`/`await` is largely syntactic sugar over generator-based coroutines. I decided to use `async`/`await`
because it's a bit easier to read and use than the generator-based coroutines.

With this implementation, the workflow is defined as an `async` function that can use `await suspend()` to intentionally
pause and wait for an external event to continue. This keeps the real code for the preflight workflow case almost
identical to the pseudo-code above:

```python
@dataclass
class PreflightWorkflow(IWorkflow):
    current_prompt: str | None = None
    response: str | None = None
    current_action: str | None = None

    async def run():
        should_home = await self.ask_operator("home the machine?")
        if should_home:
            await self.home_machine()

        should_calibrate = await self.ask_operator("calibrate the machine?")
        if should_calibrate:
            while True:
                await calibrate_machine()
                if await ask_operator("is the machine calibrated?"):
                    break
        ...

    async def ask_operator(prompt: str) -> str:
        # Tell the controlling code what we're waiting for.
        self.current_prompt = prompt
        await suspend()
        self.current_prompt = None
        # self.response is set by the controlling code before resuming.
        return self.response == "yes'

    async def home_machine(action: str) -> str:
        # Tell the controlling code what to do.
        self.current_action = "home_machine"
        await suspend()
        self.current_action = None
    ...
```

The controlling code likewise stays relatively close the psudo-code:

```python
workflow = PreflightWorkflow()
runner = WorkflowRunner(workflow)

while not runner.done():
    runner.advance()

    if workflow.current_prompt:
        print(workflow.current_prompt)
        response = input("yes/no: ")
        workflow.response = response
    elif workflow.current_action:
        print(f"Performing action: {workflow.current_action}")
        ...
```

This is neat because it lets us express the flow quite naturally with a few added `async`/`await` bits. It's less neat
because it does subvert some of the expections that `async/await` brings:

-   The workflow is a coroutine but is not necessarily a "task" in the `asyncio` sense- it's not necessarily going to be
    run in an event loop.
-   The workflow is expected to only pause at explicit continuation points via `suspend()`, so it shouldn't use things
    like `asyncio.sleep()` or other asyncio constructs that expect to be run in an event loop.
-   The controlling code is *synchronous* and doesn't use `asyncio` constructs to run and control the workflow.

Techincally speaking, the current implementation *does* use `asyncio` under the hood- it creates a new event loop for
running the workflow. However, this is an implementation detail that the workflow itself shouldn't rely on. The
workflow should follow the same principles as statecharts and communicate via actions and events.

This messiness is why this novella of a comment exists and why `WorkflowRunner` exists. I've tried to keep the less
wholesome stuff in `WorkflowRunner` and leave workflows clean of the runtime shenanigans so that we could, at
a later point, more easily move to a different way of expressing this without too much pain.

References:
-   [statecharts]: A good introduction to statecharts and how they can be used to model complex workflows.
-   [Co-routines as an alternative to state machines (2009)][bendersky-2009]: A good overview of the general idea of
    using coroutines instead of state machines with a practical example of serial message framing.
-   [Using Lua's coroutines in your game (2012)][fischer-2012]: Demonstrates using Lua coroutines for cutscenes,
    solving a similar use case to this.
-   [State-based scripting in Uncharted 2: Among Thieves (2011)][naughty-dog-2011]: Shows a similar coroutine-based
    approach for implementing cutscenes and other scripted events in a game.
-   [Cutscenes and coroutines in PICO-8][pico-8-cutscenes]: A more succint summary of the Lua coroutine approach, which
    also links to [a further example][geckojsc-2016] of using the same approach for dialog.
-   [Explicit continuations with Python coroutines (2018)][morestina-2018]: A low-level look at implementing
    suspend/resume with async/await in Python without `asyncio`.
-   [How to pause/resume an asyncio app (2024)][m2-farzan-2024]: A more recent implementation of suspend/resume with
    async/await in Python using `asyncio`.
-   [Home Assistant's data entry flow][hass-2025]: A good example of a workflow that requires user input and can be
    paused and resumed. It uses a more traditional state machine-style approach, and is useful as a point of contrast.

[statecharts]: https://statecharts.dev/
[actions]: https://statecharts.dev/glossary/action.html
[events]: https://statecharts.dev/glossary/event.html
[fischer-2012]: https://www.jonathanfischer.net/lua-coroutines/
[naughty-dog-2011]: https://www.slideshare.net/slideshow/statebased-scripting-in-uncharted-2-among-thieves/7093984
[morestina-2018]: https://morestina.net/blog/1253/continuations
[m2-farzan-2024]: https://github.com/m2-farzan/asyncio-pause-resume
[hass-2025]: https://developers.home-assistant.io/docs/data_entry_flow_index/
[pico-8-cutscenes]: https://pico-8.fandom.com/wiki/CutscenesAndCoroutines
[geckojsc-2016]: https://www.lexaloffle.com/bbs/?tid=3833
[bendersky-2009]: https://eli.thegreenplace.net/2009/08/29/co-routines-as-an-alternative-to-state-machines/
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from glimmer.common.aio import suspend_resume


class IWorkflow(Protocol):
    async def run(self) -> Any: ...


async def suspend() -> None:
    """Suspend the current workflow task and wait to be resumed."""
    return await suspend_resume.suspend(None)


@dataclass
class WorkflowRunner[WorkflowT: IWorkflow]:
    workflow: WorkflowT
    _suspend_resume: suspend_resume.SuspendResumeHelper = field(init=False)

    def __post_init__(self):
        self._suspend_resume = suspend_resume.SuspendResumeHelper(self.workflow.run(), loop="new")

    def __del__(self):
        # NOTE: Shutting down without calling cancel() will result in a `Task was destroyed but it is pending` warning,
        # so we try to call `cancel()` here in `__del__`. I have observed some unusual behavior such as
        # a `RuntimeError: cannot reuse already awaited coroutine`. If that re-appears, it might be workwhile to
        # consider how we could handle this more gracefully.
        self._suspend_resume.cancel()

    def advance(self) -> None:
        self._suspend_resume.safe_resume(None)
        self._suspend_resume.run_until_suspend(default=None)

    def cancel(self):
        self._suspend_resume.cancel()

    def done(self):
        return self._suspend_resume.done()

    def complete(self):
        return self._suspend_resume.complete()

    def cancelled(self):
        return self._suspend_resume.cancelled()

    def suspended(self):
        return self._suspend_resume.suspended()


class WorkflowError(Exception):
    """Base class for workflow errors."""

    def __init__(self, msg: str | None = None, *args):
        if msg is None:
            msg = self.__doc__
        super().__init__(msg, *args)
