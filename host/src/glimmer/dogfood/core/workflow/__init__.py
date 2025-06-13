# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Semi-cursed workflow framework.

# Abstract

Expressing and executing workflows is tricky - I mean, first of all "workflow" is an absurdly overloaded term. In this
case, a workflow is a sequential, long-running series of tasks with explicit pauses for user input or external events.
This framework provides a way to express workflows in a way that is close to sequential code and execute them in a
consistent, and observable way.

# Motivation

The motivating use case for this is the "preflight" workflow- it's a multi-step process that requires operator input on
which checks to run and requires the operator to verify the results before continuing. In sequential, imperative
pseudo-code, it looks something like this:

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

# Rationale

Workflows like the preflight workflow above lend themselves well to being *expressed* as sequential code, but actually
running these is difficult because each function call can block indefinitely, waiting on some outside event to continue.
Typically, the code that uses these workflows need to be able to carefully control execution flow, pausing and resuming
as needed based on user input or other external events.

This framework allows expressing workflows as sequential, imperative code much like the pseudo-code above. In the grand
scheme of approaches, this implementation is a bit on the wild side. By no means is it intended to be permanent or the
only way we implement "workflows", but it works well for this narrow set of workflows like preflight.

# Example

The framework can be used to express the preflight workflow as follows:

```python
@dataclass
class PreflightWorkflow:
    model: IModel

    async def __call__():
        should_home = await self.model.ask_operator("home the machine?")
        if should_home:
            await self.model.home_machine()

        should_calibrate = await self.model.ask_operator("calibrate the machine?")
        if should_calibrate:
            while True:
                await self.model.calibrate_machine()
                if await self.model.ask_operator("is the machine calibrated?"):
                    break
        ...


class IModel(Protocol):
    async def ask_operator(self, prompt: str) -> bool: ...
    async def home_machine(self): ...
    async def calibrate_machine(self): ...
```

This is very close to the pseudo-code above with a little added `async`/`await`- this marks explicit points where the
workflow can emit an **action** (like "ask the operator") and return execution control. The controlling code
can then handle the action and resume the workflow with an **event** (like "the operator responded"). The workflow
only needs to express *what* needs to happen and *when*, while the controlling code handles the *how*. The `IModel`
interface is used to decouple the workflow from the implementation details of how the actions are handled, making it
easier to test and mock the workflow without needing to implement or mock real actions.

# Action handlers

**Action handlers** are functions that are used to handle the lower-level action and event wrangling. The `IModel`
interface holds all of the action handlers, and can be implemented as:

```python
@dataclass
class Model(IModel):
    prompt: str | None = None
    answer: str | None = None

    @action
    def ask_operator(self, prompt: str) -> bool:
        self.prompt = prompt
        yield
        return self.answer == "yes"

    @action
    def home_machine(self):
        # a long-running, blocking function.
        ...

    @action
    def calibrate_machine(self):
        ...
```

The `@action` decorator is used to mark methods as action handlers. When the workflow calls these methods, the runner
handles emitting actions for entering, suspending, and exiting the action function as well as resuming the workflow
after each of these actions.

`ask_operator` is a bit special - the `yield` statement is used to explicitly suspend the workflow at a specific point
in the function. Using the `prompt` and `answer` attributes, the controlling code can show the prompt to the user and
provide a response before resuming the workflow.

# Running the workflow

Continuing the example, the controlling code can run the workflow using a `Runner`:

```python
model = Model()
workflow = PreflightWorkflow(model=model)
runner = Runner(workflow)
```

The worfklow can be started:

```python
action = runner.start()
```

The runner will start executing the workflow until it gets to the first `await ask_operator(...)` action, at which point
it will suspend and return an action. The controlling code can then handle the action and continue the workflow.
This first action is `ask_operator:enter` which is emitted before the `ask_operator` function is called:

```python
print(action.name) # "ask_operator:enter"
```

For the `enter` action, the controlling code can ask the runner to resume the workflow and actually call the
`ask_operator` function:

```python
action = runner.continue_once()
```

The runner will then execute the `ask_operator` function until it hits the `yield` statement, at which point it will
once again suspend and return. The action returned is `ask_operator:suspend`, which indicates that the workflow expects
a response from the user before continuing. The controlling code can then show the prompt to the user and resume:

```python
print(action.name)  # "ask_operator:suspend"
print(model.prompt)  # "home the machine?"

answer = (input("yes/no: ") == "yes")

model.answer = answer
action = runner.continue_once()
```

This is the basics of controlling the workflow- checkout the tests for more examples and the actual implementation of
the preflight workflow for a real-world example.


# Alternative approaches

The most obvious alternative approach is to express workflows as a state machine using a series of state classes or
methods. However, for the specific types of workflows we're interested in, this quickly becomes unwieldy due to "state
explosion". The representation of the state machine vastly outpaces the complexity of the machine itself. For example:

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

Yikes! This code is far harder to read and understand than the pseudocode. More sophisticated state machine
implementations, like [statecharts], can help with this, but still result in far more complexity than is necessary for
a workflow like this.


# Implementation

Essentially, the `Runner` needs to run the workflow until it hits an explicit "suspend" point. The workflow should be
paused, and when resumed, should pick up where it left off. At the suspend point, the workflow can emit an **action**
and should receive an **event** when resumed.

This accomplishes a few critical properties of more sophisticated implementations like statecharts without the
complexity of a full state machine:

-   The workflow communicates [actions] to the controlling code before suspending - these are things the workflow needs
    to happen before resuming.
-   The controlling code communicates [events] to the workflow before resuming - these are things that happened while
    the workflow was suspended, like user input, the result of some action, or other external signals.
-   The concept of actions and events allow the workflow to be *decoupled* from the controlling code. The workflow
    expresses *what* needs to happen and *when*, while the controlling code handles the *how*.

Python has a few constructs that could be used to implement this- including threads, generators, coroutines, and
async/await. There's several good examples of using coroutines to implement systems like this (see the references below),
so that's the heart of this approach. In Python, "coroutine" is a bit of an overloaded term- it can refer to both
generator-based coroutines (using `yield`/`yield from`) and `async`/`await`-based coroutines - in fact, `async`/`await`
is arguably syntactic sugar over generator-based coroutines. I decided to use `async`/`await` because it's a bit easier
to read and use than the generator-based coroutines.

With this implementation, the workflow is defined as an `async` function that can use `await suspend()` to intentionally
pause and wait to continue. This keeps the real code for the preflight workflow case almost identical to the sequential
pseudo-code above, with the addition of `await` to mark explicit suspension points.

This approach is neat because it lets us express the flow quite naturally with a few added `async`/`await` bits. It's
less neat because it does subvert some of the expections that `async/await` brings:

-   The workflow is a coroutine but is not truly a "task" in the `asyncio` sense- it's not necessarily going to be
    run in an event loop.
-   The workflow is expected to only pause at explicit continuation points via `suspend()`, so it shouldn't use things
    like `asyncio.sleep()` or other asyncio constructs that expect to be run in an event loop.
-   The controlling code is *synchronous* and doesn't use `asyncio` constructs to run and control the workflow.

Techincally speaking, the current implementation *does* use `asyncio` under the hood- it creates a new event loop for
running the workflow. However, this is an implementation detail that the workflow itself shouldn't rely on. The
workflow should follow the same principles as statecharts and communicate via actions and events.

This messiness is why this novella of a comment exists. I've tried to keep the less wholesome stuff in `Runner` and
leave workflows clean of the runtime shenanigans so that we could, at a later point, more easily move to a different
way of expressing this without too much pain.


# References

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

from .actions import (
    HandlerAction,
    HandlerEvent,
    action,
    ishandleraction,
    ishandlerevent,
    ishandlereventoraction,
    step_and_run_handlers,
    suspend_action,
)
from .base_runner import suspend
from .runner import Runner
from .types import Action, Event, IAction, IEvent, Workflow

__all__ = [
    "Action",
    "Event",
    "HandlerAction",
    "HandlerEvent",
    "IAction",
    "IEvent",
    "Runner",
    "Workflow",
    "action",
    "ishandleraction",
    "ishandlerevent",
    "ishandlereventoraction",
    "step_and_run_handlers",
    "suspend",
    "suspend_action",
]
