# Changelog

[TOC]

## Pre-release sprints

## Match 20th, 2026

The last two weeks have focused on fixing up issued identified during dogfooding and reporting. Several lower-level changes were made to how the host handles persistence and storage to lay the groundwork necessary for reporting.

On the user-facing side:

- Preflight's calibration for nozzle offsets and bottom camera properties is now persisted, so that even if Glimmer is restarted, these calibrations will be retained. (#27)
- Preflight automatically parks the head after checking board fiducials, and flight now parks the head after completing a job, ensuring that the workspace is clear for the operator. (#47)
- Preflight also now moves the nozzle to safe Z after confirming feeder pick positions. (#69)
- Preflight's buttons for "skip" and "redo" are now consistently displayed across the different steps, so now the operator isn't subjected to an unsolicited, bizarre captcha while stepping through preflight. (#72)
- Likewise, flight's buttons have been updated to be more consistent, as once a job is done (cancelled or completed), the buttons are now "exit" and "restart", removing the confusing and non-operative "cancel" button. (#71)

On the internal side:

- Added `glimmer.dogfood.common.datastore` to gather the disparate `IStore` patterns into a single, re-usable library. This removes a lot of similar and repeated `IStore`/`ISession`/`StoreStub`/`SessionStub` code. This pattern is largely the same, but generalized so that it's easier to work with multiple models and easier to setup for testing. It also more closesly matches patterns seen in `sqlalchemy` and similar libraries, making it easier for us to adopt an ORM under-the-covers if needed in the future.
- Added `glimmer.tools.schema_generator`, a basic tool to generate typescript type files for the host's RPC schema. This is rudimentary, but it does work well enough for the time being. In the future, we might want to explore using a more established IDL like `typespec` to generate both host and client types, but this works for now and doesn't require us to change how the host's `Schema` types are defined.
- Flight's top-level RPC schema was reworked to use a more compact `PlacementOverview` schema instead of the full `Placement` for the overview screen. This greatly reduces serialization overhead and payload for the often-updated overview screen, making it feasible to have jobs with hundreds of placements without overwhelming the host and client. (#68)
- RPC notifiers were re-worked to switch away from using `async` generators in favor of passing in a synchronous `notify` function. This change simplifies the infrastructure needed to support notifiers and makes it easier to actually use notifiers in RPC controllers. It additionally made capturing notifications for tests easier and more deterministic. This enabled the removal of a handful of complicated and hacky `asyncio` code. See commit d11620f for more details.
- A small but noteworthy change was setting `aiohttp`'s handler cancellation to `False`. This was previously enabled due to the way we handled websocket shutdown, but the newer approach makes it unnecessary. Disabling it prevents some surprising behavior where `aiohttp` can *hard* cancel handlers in a way that can lead to lost updates and other gremlins, so it's best avoided.
- Cleaned up various small instances of unused code throughtout the codebase, including removing the now unneeded `glimmer-gallery` esbuild plugin as the `import-glob` plugin can handle everything it did.

## March 6th, 2026

The last three weeks have focused on addressing feedback from the latest round of dogfood testing at Opulo and building out features required for alpha.

On the user-facing side:

New features:

- Once a flight is done, the operator can immediately restart it without having to go through preflight again. #48
- The operator can now reset placements and boards during flight, allowing them to be re-attempted.
- Feeders now have rotation, which along with the part rotation in tape is used to determine the initial rotation of the park when picked. This allows using the back row of Photon feeders. #29
- Cancelling a flight no longer immediately kicks you back to the job setup screen, allowing the the operator to review or restart the flight. #48
- When viewing a placement with a nozzle during preflight review, it moves the nozzle 1mm above to avoid touching paste, and the UI now has note about it. #40
- Added rudimentary support for "board instances" in `job.toml`.

Bug fixes:

- After some parallel parking lessons, the machine now defaults to parking itself at the rear center (if not explicitly told otherwise in `settings.toml`). #30
- Found the missing icon in preflight's side bar after a brief search in its usual hiding spots. #41
- Changed preflight review's `Park & return` button to `Return to review` with an icon. #38
- Empty or irrelevant sections of flight's monitor sidebar are now hidden to avoid startling the operator. #53
- Flight's monitor now shows the more meaningful "step-by-step" label instead of "paused". #54
- Fixed several cases where the HTML `title` attribute was incorrect used by some of our custom elements, which lead to the title appearing persistently (and annoyingly) when hovering over large elements like panels. #31
- Fixed a rare and spooky bug that would occur where trying to manually confirm part alignment after a failed retry would crash.

On the internal side, notable changes include:

- An overhaul of the host's RPC infrastructure:
    - The most impactful change involves how the application's notifications are wired up:
        - Previously, notifications were "scattered": the rpc service provided `.notify()` which was passed into application-level `rpc.setup()` where store change event handlers were registered that would handle transforming domain types into schema and then invoking `notify()`. This logic lived outside of the typical `rpc.Controller` instead of working with it.
        - The new approach flips this: controllers now have `@rpc.notifier()` methods that are async generators that listen to the store change events and yield schema. It's a subtle change from the perspective of the application code, but it makes it much easier to reason about notifications ensures all serialization logic is contained in the rpc controllers.
        - Since `rpc.notifier`s are started on a per-client basis, they can now proactively send the client the current data on connection, simplifying a bit of the client logic.
    - Instead of using WebSockets bidirectionally for both calls and notifications, calls have been moved to using regular http (via `fetch`). This has a few notable benefits: calls are now more easily debugged using browser devtools and our websocket code is now far, far simpler due to only needing to handle unidirectional communication.
    - A bunch of code related to `jsonrpc`, `web`, and `websockets` was vastly simplified or removed.
    - `glimmer.common.events` saw some love to support using events as an async stream, needed by the `rpc.notifier` methods.
- `app.feeders` was vastly simplified while implementing feeder rotation (#29), it's now a very thin layer that avoids keeping its own, duplicate state.
- `flight`'s model was reworked to lift all operations out of specific models (`Flight`/`Placement`/`Board`) and into a common `operations.py` module. This was especially useful in simplifying and clarifying cross-model operations, such as handling "reset placement" in a way that allows the containing board to be restarted if needed.
- `flight`'s models also gained `TimeSpan` fields describing how long things take, a first step towards capturing timing information needed for reporting. #56
- `glimmer.common.schema` gained caching, enabled by the new `glimmer.common.lru_cache`. This helps a lot with serializing large structures, like `flight.rpc.Flight`. This improved the run time for `flight_test::test_checked[ftp]` from 27s to 12s. More gains are possible and I've started writing basic benchmarks for schema/serialization performance (#67).
- `glimmer.common.geometry` saw some minor changes to improve performance, largely microoptimizations that were found through profiling.
- Fixed up how `simulation_tests/flight_test` waits for completion, allowing the `ftp` test to pass even though it's pretty slow. Instead of just waiting a fixed amount of time, it instead checks that the flight isn't stuck on the same thing for too long.
- Example data generation saw some helpful changes. First, the `GeneratedOutputFixture` now stores each test's generated data in a seprate directory and explicitly removed old data before the test runs. This makes it easier to review changes to generated data. Second, a few helpers were added in `common/gallery` to aid with generating gallery entries from example data in an effort to make these a little less fragile when example data is regenerated. Combined with `import-glob`, this makes adding gallery entries based on example data a lot easier.

## February 13th, 2026

The last two weeks have focused on wrapping up host-side architecture changes, improving flight's operator-in-the-loop workflows, reworking flight's UI, and setting the ground work for reporting.

Architecture changes were mostly just tidying up after last sprint's big moves, and a few minor changes to make testing easier. The most noteworthy is the slight tweaking of the _repository_ pattern: previously modules (like flight, preflight, job, etc.) would define an interface and provide a default implementation for their repository, now, they only define a `Store` interface. App is responsible for providing the implementation, and the single, concrete `Datastore` satisfies the `store` interfaces for all modules. This small shift eliminates passing around multiple repositories to each module, allows better concurrency control, and simplifies testing.

The largest changes were around _flight_, specifically the operator-in-the-loop workflows. This sprint rebuilt these workflows from the ground up into _takeover_ workflows. During flight, the operator can choose to take over a placement during feed, pick, or align, which gives the operator control over the machine and the outcome:

- In feed takeover, the operator can retry feeding, confirm that the part was fed, or abandon.
- In pick takeover, the operator can retry picking or feeding, manually jog the machine, update the pick position for the feeder, and confirm or abandon.
- In align takeover, the operator can retry aligning, picking, or feeding, adjust detection options, manually jog the machine to align the part, and confirm or abandon.

Confirming moves the placement to the relevant _success_ state, and abandoning moves it to the relevant _failed_ state (for example, `picked` or `pick failed`). Once a placement has been taken over, the job is suspended until the operator either confirms or abandons. This eliminates uncertainty around what will happen next, as there is no blind "advance" from operator takeover. An extensive suite of tests exercising the various workflows and expectations has been added in `flight/service_test.py`.

Flight's UI was also rebuilt to better represent the new behavior of autonomous mode and, of course, to support the new operator takeover states. The overview screen gained new buttons for takeover and retry along with a new placement details dialog that allows you to inspect previous placements, including viewing its alignment image. Overview also shows both the last action performed and the next action that will be performed. The takeover screens have been reworked from the old "operator" screens, largely simplifying them and making their respective actions more clear.

In addition to these highlights, some minor but still worth mentioning changes are:

- The client's `jsonrpc` and `connection` stuff was reworked and reorganized. The new `@glimmer/rpc` package provides a much clearer and simpler interface for interacting with the host, vastly simplifying the `store`s throughout the client. It also provides automatic global and store-level tracking of outstanding RPC calls, making it easier to display loading or pending states to the user.
- Dependencies for both the host and client were updated, with only one dependency preventing the host from updating to Python 3.14.
- More unused code was removed, with a bunch coming from the client this time.

## January 30th, 2026

The last month of changes have been in service of vastly simplifying the host architecture and implementation and addressing tech debt.

As of right now, this work on the host side is largely complete. Job, preflight, and flight are all functional and have a suite of tests at the service, rpc, and simulation level. There are still minor things to clean up, but the bulk of the work is done. The client is mostly done except for flight, which still needs a bit more work, but is close. I have also fully implemented job persistence- any changes to job data in preflight or flight are persisted.

Summarizing the changes is difficult, so this is a bit long. First, let's talk about why this was necessary. Frankly, I overdid the previous architecture. There were many issues with it, but the biggest ones were:

1. The "framework" approach resulted in state being scattered across various concepts and areas. Activities were stateful and had a navigation stack, services were stateful, often duplicating state within models. Models didn't just implement business logic, they also handled notifications and persistence.
2. Fura conflated concurrency, commands, and RPCs and did none of them particularly well. Not every service needs to run in a worker, and they often managed their own concurrency seperately from Fura (like `cameraio`). Not every method on a service needs to be available via RPC, but Fura forced this and therefore forced services to expose their data and interfaces using `pydantic` classes, which adds overhead and limits internal usage of services. Fura obscured the lifespan of services, making it difficult to know when a service was available and difficult to shut them down cleanly.
3. Because of Fura, framework, and other aspects, just implementing `main` was difficult. `glimmer.leash` existed solely _because_ the core functionality of Glimmer was difficult to access outside of a Fura/Framework setup. This made things hard to test and hard to reason about.

> Sometimes, developers get hyper-focused on tackling the immediate technical challenges in front of them that it prevents them from reflecting on past decisions. It's like you take a fork in a road, and find you need to climb a mountain. The faster route to your destination may be to backtrack, and take a more direct route without a mountain in the way.
>
> - Will McGugan

The newly refactored code does away with framework, Fura, and a few other things. The key concepts are:

- **Models** represent state and business logic. They alone are responsible for the "rules" of the application, and many of them are state machines. They are the core of the application and depend only on other models. Models are regular Python classes (dataclasses) and are not concerned with how they are persisted or serialized.
- **Repositories** is where all the state _lives_. Repositories are used to store and retrieve model, and are long-lived and stateful. Repositories also control concurrent access to data, providing "transaction"-like primitives.
- **Services** represent _actions_, _operations_, or _use cases_. These are also called "Use Cases", "Application Services", or the "logic layer" in similar approaches, and are usually disambiguated from _infrastructure services_ (like a `machine`). Services carry out actions by using repositories to access domain models, modifying them, and saving them back to the repository. Services can use multiple repositories and other services (including infrastructure services) to carry out their use cases. Services are stateless and emphermal, they should be able to gather all of the information needed to carry out their use case via their dependencies.

These concepts describe the absolute core of the application. The primary interface is through the **services**, and using them should feel pretty natural:

```python
app = create_app()

with app:
    job = app.job()
    # job is a job.Service

    job.load("example.toml")
    job.set_placement_enabled("ring-light", "D1", enabled=False)

    for placement in job.get().placements:
        print(" - {placement.name}")

    preflight = app.start_preflight()
    # preflight is a preflight.Service
    preflight.mechanical_home.start()
...
```

This makes writing tests, adding features, and changing code far easier. It also entirely solves the **leash** use case, as writing scripts that utilize Glimmer's functionality should work exactly as described above.

Building on top of the core, additional concepts are introduced to build out the _external_ interface:

- The **Web** layer provides a web server and an RPC service. This part is entirely generic and independent of the application. It manages its own concurrency as it runs in a separate thread. It handles incoming requests and hands them off to _controllers_ via _routes_.
- The **Web interfaces** consist of application-specific **Controllers** that bridge the world between the web layer and the services that form rest of the application. Controllers define specific **methods** that the web layer can route requests to. For example, the `job` controller provides `get()`, `set_placement_enabled()`, etc. Controllers use _services_ to actually do stuff, and then use **Schemas** - special purpose data transfer objects - to handle serialization and deserialization to and from domain models.

This part is entirely optional, the application and its services are entirely independent from the layers that expose it to the outside world. The leash use case probably doesn't need Web and RPC, but it could be optionally added at any time. When Glimmer is started as an application, `main` just handles creating and starting the web stuff in addition to the application:

```python
app = create_app()
web = create_web()

setup_routes(app, web)

with (app, web):
    print ("ready!")
```

Which brings us to `App` and its purpose. App holds all of its repositories in a **Datastore** container and controls the lifespan of external and application services. App provides _factories_ to create domain services, providing the services with all of their dependencies. The app, the datastore, and stateful application services have **lifespans**- essentially startup and shutdown hooks, and app handles aggregating the lifespan of everything it owns. This ensures that resources are cleaned up correctly when the app is shut down.

Altogether, this involved removing or repurposing a ton of code and adding a few things:

- Entirely rebuilt flight, simplifying its data model and state machines and vastly simplifying its _worker_.
- Added a service specifically for keeping track of generated images. This is used for both sending images to the client (via `web`) and for reporting. This allowed me to remove `cameraio`'s "virtual" stream.
- Added `lifespan`, used to manage startup and shutdown of services. It is similar to `contextlib` and _context managers_ but handles exceptions in a way that prevents losing or suppressing exceptions from context managers.
- Added extremely simple `background.Scheduler` to let services spawn simple, short-lived blocking tasks. The job repository uses this to save changes to disk in the background, for example.
- Reworked `glimmer/rpc` and bits of Fura into `web.Server` and `rpc.Service`.
- Reworked `common/jsonrpc` to better support both http and websocket transports and to have explicit separation between async and sync handlers.
- Removed all of `dogfood/framework`
- Removed all of `common/fura`. Services now manage their own concurrency.
- Removed all of `dogfood/main`, superseded by a simple `main.py` and app lifespans.
- Removed `glimmer/rpc`, superceded by `web.Server` and `rpc.Service`.
- , it's been replaced by app's image service.
- Removed `glimmer/leash`, as `App` can be used directly in leash-like contexts.
- Removed all of the old `glimmer/app` package.
- Removed `glimmer/subsystems/project`, it hasn't been used since early protoypes.
- Removed various bits of unused code from `common`:
    - `aio/periodic.py`
    - `functools_ext.py`
    - `protocol_proxy.py`.
    - `pydantic_ext.py:pluck_matching_attributes`
    - `registry.py`
    - `threading/call_queue.py`
    - `threading/capture.py`
    - `threading/deferred.py`
    - `unstructure_converter.py`
    - Removed `LoopingThreading.pause()` and `resume()`.
- Removed various bits of unused code from `pnp`:
    - Most of `_pnp_robots.py`
    - `board_pose_measurement.py`
    - `backlash_measurement.py`
    - `nozzle_mark_offset_calibration.py`
    - `nozzle_offset_calibration.py`
    - `simulated_robots.py`
    - `position_file.py`
    - `position_file_test.py`
    - `reference_data.py`

## December 19th, 2025

Highlights:

- Preflight's rework has been largely completed and it's now feature-complete. All steps on the host side have been updated to use the new service/activity/schema pattern, and the client has been updated to work with the new host changes. This refactor simplified a significant amount of code and made it far easier to write more tests! The new suite of tests enabled generation of example data for the client, making it possible to use the gallery to view every state of every preflight step.
- Reworked how Dogfood handles feeders, decoupling it from the Photon-specific interface. This opens the door to supporting other feeder types, but the change was mostly made to facilitate testing. Dogfood now consumes a `IFeederService` interface, where `PhotonFeeders` is one such implementation. There's also a `DogtreatFeeder` implementation that represents the "simplest possible feeder service" which is useful for testing as well as an aggregate `FeederServices` that manages using multiple `IFeederServices`. Dogfood ultimately creates concrete implementations via `AppFeederServices`, which also handles updating feeder configuration from the Job's `Feeder` model.

Noteworthy:

- The host's `glimmer.common` saw some new features and fixes:
    - Absorbed the broadly applicable `result`, `schema`, and `statemachine` modules from `dogfood.framework`.
    - New `protocol_stub` provides a simple, narrow, type-safe way of creating stubs for `typing.Protocol` types without having to tediously hand-write stub implementation classes. This was used extensively for creating tests for `preflight`.
    - `OneShotEmitter` provides a simple way to have a one-time event emitter.
    - Serialization of `jsonrpc.Response` and `Notification` was changed to fix an an issue where serialization would sometimes cause Pydantic to emit spurious unexpected type warnings.
- The client gained a few features that made it much easier to implement stores and views for Dogfood's activities:
    - `yrsa`'s new `IStore.leaves` property and `@watch` decorator make it far less verbose to use store state within a component, which was transformative in simplifying the client-side parts of `preflight`.
    - New `hold` directive and `BusyKeeper` helper make it easier to handle form controls that modify host-side state, such as joggers and light sensitivity sliders.

## November 28th, 2025

Highlights:

- Refactored & reimplemented Dogfood's core `Job` model and constituent `Board`, `Placement`, `Fiducial`, and `Feeder` models. This replaces the previous read-only `job_config` models with a "rich" model that specifically supports **mutation** and **persistence**, so that changes can be saved back to `job.toml`. This also makes various interactions with the `Job` easier to use throughout the codebase, with helpers like `Job.feeders_for_preflight` and `Job.feeders_for_flight`.
- The fundamentally different way of modeling `Job` and the requirement to support persistence and reporting requires substantial changes to downstream users, as such, `setup_job` has been updated, `preflight` in about 3/4 of the way done, and `flight` hasn't yet started. The codebase isn't in a usable state at the moment, but we're getting there!
- Speaking of `preflight`, refactoring is underway to support `Job` persistence and reporting but also to detangle step implementations. Previous step implementations worked well enough, but the "god class" approach made it difficult to test, isolate, and accommodate future changes. The new implementations adapt a set of patterns that provide structure and clear responsibilities. Using `CheckFeeder` as an example:
    - The **service** (`CheckFeederService`) is the primary API for the step. They take a _model_ and various external services (like `IMachineService`) and wire them together. They are glue code, and shouldn't contain much logic. This would be the class that a `leash`-like script would interact with.
    - The **model** (`CheckFeeder`) is a rich, mutable model of the underlying _logic_ - the states it can be in, the ways the operator can move through the check, etc. It does not know about interacting with the machine or anything like that. It is a very "sans-io" approach - all of the I/O happens in the _service_, and the service tells the model what happened.
    - The **activity** (`CheckFeederActivity`) exposes the _service_'s methods to the client over RPC. It's analogous to a request handler. It uses _schemas_ to encode and decode the _model_ and _service_ state. These are largely the same, just with the introduction of `schema`.
    - **schemas** are used by the _activity_ to encode and decode response and request data. Schemas explicitly define the fields that are sent to the client and the format they're in, allowing us better control over what the client sees - meaning we can do nice things like present `BoardPose` as `position` and `rotation` instead of just a bare matrix.
    - Compared to the previous approach:
        - The old `CheckFeeder` has been split into `model.CheckFeeder` and `CheckFeederService`
        - The old `Feeder`, `PresentFeeder`, and `ConfirmedFeeder` types have been superceded by `CheckFeeder` and `schema`.
        - Likewise, the old `CheckFeederActivity.State` and `FeederSummary` have been superceded by `schema`.
        - The old `IProvider` has been renamed to `IMachineService`.
        - The old `IRepository` has been removed in favor of `Event`s.
    - Updating the steps to this new pattern is a work in progress:
        - Check mechanical home: done
        - Check visual home: done
        - Check primary nozzle: done
        - Check bottom camera: in progress
        - Check secondary nozzle: done
        - Check feeders: done
        - Check feeder: done
        - Check boards: not started
        - Check board: not started
        - Check fiducial: not started
        - Review: not started

## November 14th, 2025

Highlights:

- Added support for _part rotation in tape_, allowing part alignment to pre-rotate the part before iterative aligning based on its starting orientation in the tape. This has been wired up throughout Dogfood and Pick and Place.
- Significant improvements to vision accuracy, tightening tolerances on both simulated and ground truth tests by nearly an order of magnitude. This is largely due to fixing how image-space coordinates (pixels) are interpreted- previously, we incorrectly assumed that positions returned by contour and corner detection describe pixel centers, but they actually describe the top-left corner of the pixel. Detection functions have been updated to properly adjust pixel coordinates and tests have been added that explicitly check against synthetic images to establish baseline tolerances.
- Various pick and place vision results (part detection, fiducial detection, etc.) have been updated to show more useful information, including a camera scale ruler, expected feature size, and superimposed edge detection results.

Noteworthy:

- Updated preflight's review screen to include placements, allowing the operator to jog the camera and nozzle over specific placements in addition to fiducials.
- `CameraPose`'s "crop" functionality has been completely re-worked. The previous behavior can be thought of as trying to create a new camera pose for an imaginary camera centered on the cropped area center. This meant that using the same camera space coordinates in both the parent and cropped pose would address _different_ pixels. The new behavior ensures that the same camera space coordinate in both parent and cropped pose coorespond to the same pixel. This means that camera space values are valid for all poses derived from a given parent pose. This is particularly useful for cases like center cropping, where quantization of pixel coordinates required to construct the cropped image could mean that the cropped image center is not the exact same pixel as the uncropped center. Code that tries to work backwards from cropped pixels to uncropped pixels would suffer from small errors introduced by the shift. With this change, those methods can work in camera space knowing for certain that the pixels will line up as expected.
- changed how `Angle` is serialized from radians to degrees, since it's more useful for human-readable formats like `toml` and such.
- `VisionImage.crop()` was improved to properly handle croping on subpixel boundaries.
- `Annotator` saw some new features including `draw_camera_scale_ruler()`, `draw_posed_image()`, and expanded functionality for `zoom()` and `zoom_px()`.

## October 17th, 2025

Highlights:

- More progress on _flight_, bringing it closer to feature complete for dogfooding. Flight's _runner_ now manages a background worker that handles automatically stepping through the job, updating the client, and listening for pause events. This means it's possible for the first time to _start_ flight and have it autonomously complete the entire job without operator input. The Flight UI, including the operator-in-the-loop review screens, has been updated to expose the new functionality.
- Flight can now be started from the end of _Preflight_. For the purposes of testing, flight can also be started directly from the _setup job_ screen, though that will likely cause some gremlins!

Noteworthy:

- Dogfood's `framework` was reworked to better accommodate the needs of _flight_. Changes include easier access to activity context, simplier and more robust navigation between activities, simplier activity metadata and state types, consistent lifecycle callback ordering, simplier and more type safe testing, and better code organization. (See 728865a8)
- `glimmer.common.threading` was updated to ease debugging and fix a few issues: Logging was added to `BaseThread`, A race condition in `LoopingThread` was fixed, `shutdown` and `events` now show more useful information when logging, a deadlock condition in `CallQueue` was fixed, `CallQueue` was further simplified, and `deferred` gained `defer_lazy()` to allow for non-eager task scheduling, and a threadsafe `itertools.count()` helper was added.

## October 3rd, 2025

- Initial buildout of _flight_'s functionality and user interface, including special workflows for operator-in-the-loop oversight of the _feed_, _pick_, and _align_ phases. It's now possible to complete a placement job! There is still work to do, as it currently requires the operator to manually click through one step at a time and there's other bits of polish that need to be done, but the vast majority is in!
- Reworked `job_config`'s relationship to preflight and flight, creating a distinct _setup_ workflow that precedes preflight. This makes `job_config` a proper shared type across the three phases, making it a bit easier to understand how data flows from each phase to the next.

## September 19th, 2025

- A refactor of preflight's data model. Dogfood has three "phases"- _setup_, _preflight_, and _flight_ and each phase needs to hand off data (like boards, feeders, etc.) to the next phase. Preflight's goal is to take "unconfirmed" items and walk through confirming them, for example, it may start with a feeder and it needs to check its presence and set its pick location. When it's done, it produces a _confirmed_ feeder that is definitely present and has a pick location. This "confirmed" data is ready to hand off to _flight_ to actually carry out the job. Previously, preflight's various data models were spread across its various steps and the provider. This refactor makes it far easier to give preflight the incoming, unconfirmed items it needs and easier to take the outgoing, confirmed items and pass them on. This change also let us simplify some other aspects, including the provider and tests! See commit b6906c49 and follow-ups for more details.
- Initial work on the _flight_ phase. This includes enough of the core concepts, data models, and functionality to implement a basic test (`test_with_ring_light`) that completes a job within the simulator! Flight is executed via a `Runner` that works similar to a debugger that lets you perform one step at a time (feed, pick, align, place, discard, etc.) as well as set _pause points_ such as `pause_on_next_error`. While paused, a specialized _review_ controller can be used by the operator to inspect, modify, retry, cancel, or continue. For example, when paused after `align`, the operator can review the result and choose to continue, retry the alignment, retry picking and aligning, retry the whole placement, or cancel and skip the alignment.
- Changed the way that `Activity` actions are exposed to RPC via Fura. Previously, it used a pretty hacky strategy that essentially used a single, un-typed RPC `call_action` and then manually validated and routed from there, which effectively repeated the same logic that Fura already does! This has been replaced with a far better and more robust strategy that exposes each activity action as a separate RPC and utilizes Fura's built-in routing and validation. See commit 0deda64 for more details.

## September 5th, 2025

This _twelve week_ mega-sprint encompassed finishing up the "dogfood" feature slice, testing at Opulo HQ, identifying issues, and the significant re-work that followed.

Dogfood had the most significant changes:

- Almost the entirety of `dogfood` on the host and client was reworked from scratch with a new underlying framework. This newer version is more flexible, easier to test, and is better suited to accommodate the requirements for both the dogfood slice and the overall application.
- Dogfood's new `framework` provides a lightweight, **modal** application framework. It's deliberately similar to _textual_ and _android_, using concepts like `Activity` and `actions` to encapsulate the application's different "modes".
- Dogfood's new `preflight` replaces the previous coroutine approach with discrete state machines and associated activity classes. Despite the increase in code, it's a decrease in complexity as this approach decouples steps from one another, makes it easier to test each step, and makes it easier to make changes.
- For the time being, `flight` has been removed- that's the next thing major goal.

To support all of this, various other systems were changed.

Common:

- Improvements to `Emitter`, including `.has_listeners`, `.clear_listeners()`, and `.remove_listener()`, better error handling that deals with nested event listeners, and robust handling of removing or adding listeners during callbacks.
- Improvements to `threading` including a separate `threading.CallQueue`, better performance for `Promise`, and updated typing annotations.
- Improvements to `fura`, including better error handling.
- Improvements to `jsonrpc`, with better error handling and updated type annotations.
- Added `glimmer.common.marks` for creating mark decorators for adding metadata to classes and methods.

Pick and Place:

- Updated `PickAndPlace` to support an expanded nozzle offset calibration. Added `.clear_nozzle_rotation()`, `.measure_nozzle()`, and `.save_nozzle_xy_offset()`.
- Added `PickAndPlace.measure_visual_home_fiducial()` and `save_visual_home_position()`.
- Added `PickAndPlace.disable_steppers()` to allow the operator to manually move the axes
- Updated `bottom_camera_calibration` to use a separate `CameraCalibration` type instead of re-using `CameraSettings` since the latter contains additional, non-relevant fields like `settle_time`.
- Added `PickAndPlace.get_part_pose()`.

Simulator:

- Added the ability to load simulator configuration (boards, feeders, etc.) from a toml file.
- Added new simulator-specific gcodes for adding and removing boards, setting up photon feeders, resetting the simulator, loading configuration, and removing spawned parts.
- Added configurable reply and move delays.
- Fixed a bug where re-used pty fds combined with garbarge collection of un-closed `VirtualSerialPortIO` would sometimes cause tests to inexplicably fail.

CameraIO:

- Updated startup to attempt to automatically determine the top and bottom camera device names if none are specified.
- Added `cameraio.get_vision_snapshot_url()` and `cameraio.set_vision_snapshot()`.

MachineIO:

- Expanded `rs485io` to properly handle more edges encountered when using Marlin's M485. Specifically, it handles the case where a valid reply is included in the same response as an unexpected packet.

Other:

- Updated the dependencies for both the host and client.
- Fixed up various lint issues.

## June 13, 2025

Dogfood:

- Reorganized various bits:
    - Added `DogfoodApp` to manage activities.
    - Moved non-dogfood-specific code into `glimmer.dogfood.core`.
    - Moved all domain-logic and value types into `glimmer.dogfood.models`.
    - Moved all of the workers and "runtime" logic into `glimmer.dogfood.main`.
- Refactored `DogfoodActivity`:
    - Split `DogfoodActivity` into `DefaultActivity`, `FlightActivity`, and `PreflightActivity`.
    - Added `ActivityContext` to manage shared state between contexts.
    - Added `DogfoodApp` to manage app state and activities.
- Re-worked the basic `_workflow` module into a more sophisticated framework `glimmer.dogfood.core.workflow`, which better handles introspection and execution of workflows, especially with long-running actions.
    - Updated flight and preflight workflows and activities to use the new workflow framework.
- Started wiring up unidirectional data flow for UI state:
    - Added `app.UIState` for collecting all UI state.
    - Added `PreflightUIState` for collecting preflight UI state and wired it up to `app.UIState`.
    - Wired up state change events throughout activities.
- Tweaked the preflight workflow:
    - Removed the special-case "cancel" answer, instead just handle `cancel` via the activity.
    - Tweaked prompt options to better align with the messages shown to the user.
    - Removed unnecessary image save in `preflight_activity_test`.
- Updated the `cameraio` worker to use a `ThreadWorker` instead of an `AsyncWorker`, since it's not supposed to run in an asyncio loop.

Pick and Place:

- Updated `fiducial_detection` to use the `canny_aperture_size` parameter for `detect_nested_circles` to help join nearby contours, leading to better detection.
- Fixed goofy log message in `pnp.calibrate_xy()`.
- Fixed `visual_seeker`'s log name.

CameraIO:

- Updated `cameraio` to support automatic discovery of the simulator and its simulated camera feeds.
- Added `MJPEGMultiStream.url()` for fetching the URL of a specific stream.

Simulator:

- Added `machineio_shell`, making it easier to test full machine functionality in tests.
- Expanded `simulator.dotrun` to store more information about the running instance, specifically the URLs to the simulated camera streams. Also updated it to use `app_paths.runtime()` instead of `/tmp` to store the runfile.
- Added `MJPEGStreamShell.top_camera_url`, `MJPEGStreamShell.bottom_camera_url`, and `MJPEGStreamShell.overview_camera_url`.

Vision:

- Updated `nested_circles`, added the `canny_aperture_size` parameter, changed from using contour perimeter to contour area for filtering, and made it where it always returns a result instead of sometimes returning None.

Common:

- Reworked `SuspendResumeHelper` to have less edge cases, less surprising behavior, and better accommodations for usage with `workflow`. Added comprehensive tests.
- Updated the `rpc` <-> `fura` bridge to log exceptions when executing commands fail.
- Updated `app_paths.runtime()` to fallback to `cache()` if the environment variable isn't set, matching `glib`'s behavior.
- Added `resources.ancestor_paths()` and `resources.package_root()` helpers.
- Updated `jsonrpc.Method` to eagerly resolve forward type annotations.

Other:

- Added `coverage.py` to project dependencies.

Client:

- Implemented basic `dogfoodStore` for interacting with the host's `DogfoodApp` and `UIState`.
- Implemented basic view for the default activity.
    - Displays the job configuration - including boards, placements, and parts.
    - Supports enabling and disabling placements/boards.
- Started implementation of the view for the preflight activity:
    - Displays overall progress.
    - Displays the current prompt and options.
    - Supports responding to prompts.
    - Supports displaying the visual home and nozzle calibration images, although the implementation is janky.
- Fixed a few issues with `<gl-button>`:
    - Fixed button hover style.
    - Fixed test failing due to empty element.
- Gardening:
    - Updated dependencies.
    - Fixed up tests with lint issues introduced by new eslint version.
    - Fixed up styles affected by changes to stylelint config.
    - Fixed up `serve.ts` where the return type of `context.serve` changed.
    - Updated typescript config to target `es2024` and Baseline 2025 features.
    - Removed set operations, since they're now available in all major browsers.
    - Re-worked client build scripts so that `dist/` is used as the output _and_ serving directory.

## June 6th, 2025

This sprint continued the work on the "Dogfood" use case, expanding on the functionality built during the last sprint and getting the host side built up enough to begin work on the client. The host side can now run in "dogfood" mode with RPCs wired up to talk to the big `DogfoodActivity` instance. The activity's preflight and flight workflows have been improved with clearer implementations and much better tests. The new job reporting functionality keeps track of events that happen during these workflows and "saves as it goes" so that there is always _some_ record of what happened during a job. We also now have tests using the `ring-light` board, which is the board we intend to use during real testing.

Underneath these shiny new features is a variety of improvements to various bits in the codebase, one of the more significant ones is lazy annotations for `VisionImage`, which makes it a lot easier for various vision operations and result types to add annotations without fear of wasting CPU cycles.

Next sprint will shift focus to the client, wiring up the basic interfaces for interacting with the `DogfoodActivity`.

Dogfood:

- Initial pass at running dogfood as a full application:
    - Glimmer's host can now be launched into "dogfood" mode with `python3 -m glimmer.dogfood` where it starts up similar to the normal Glimmer app but with the limited dogfood-focused functionality. This starts familiar `cameraio` and `rpc` workers alongside an `activity` worker, which handles setting up `machineio` and the `DogfoodActivity` and exposes a limited set of RPCs for the client.
    - added `AppRunner`, `activity_worker`, `cameraio_worker`, and `rpc_worker` along with `settings` and `__main__.py`. Mostly based on existing code from `glimmer.app`.
    - Re-worked `DogfoodApp` into `DogfoodActivity` and made it where it doesn't have to worry about connecting to the machine.
- Added job reporting:
    - Created `JobReport` and `TimelineItem` types along with a variety of `TimelineItem` subclasses for the various things that happen during a job.
    - Updated preflight and flight workflow actions to add entries into the job report.
    - Added `ImageAttachment`s so that job reports can save both the annotated result images and the original images captured by the camera for `VisualSeekResult`s and `PartAlignmentResult`s.
    - Added job report serialization and saving using JSON text sequences (from `glimmer.common.json_seq`). This allows the job report to save items as they are added to the timeline, ensuring that the report is saved even in the event of a hard crash.
    - Updated `PhotonFeeders` return a `FeedResult` instead of just a pick location so that more details can be stored in the job report.
- Improved how preflight & flight workflows are implemented and tested:
    - Added `_workflow.py` helpers and created from common bits between `flight_workflow.py` and `preflight_workflow.py`.
    - Updated `flight_workflow` and `preflight_workflow` to use the new `_workflow` helpers.
    - Reworked the preflight and flight `IAction` types into `IComponent`, removing the need for the workflow class to keep a bunch of state.
    - Reworked how `prompt`/`report` work by utilizing the new `suspend()` global provided by `SuspendResumeHelper`, making them simpler to implement and easier to understand.
    - Reworked workflows to use enumerated prompts/reports instead of bare strings, making it a bit easier to test.
- Added tests using the `right-light` board, since that's the board we'll be using for dogfooding!
- Other improvements:
    - Updated flight workflow to use the part's configured nozzle for picking/placing.
    - Fixed up `test_preflight_check_feeders()` to check preflight's completion correctly.
    - Updated various bits of `dogfood` to use new `PlacementPose`/`BoardPose` stuff.
    - Updated `flight_simulation` to use lazy annotations.

Pick and Place:

- Re-worked `BoardPose`, `PlacementPose`, `PlacementInfo`, and `BoardPosedPlacements`:
    - Moved `placement_info` to `position_file` and reduced its scope to only reading data from `.pos` files.
    - Renamed `PlacementInfo` to `PositionFileItem` to better reflect its purpose.
    - Removed usage `PlacementInfo` throughout `PlacementPose` and friends.
    - Reworked `PlacementPose` and `BoardPose` to be well-behaved dataclasses.
    - Moved `_test_helpers.py` to `reference_data.py` to better reflect its purpose.
- Improvements to `part_alignment` and `visual_seeker`'s result types:
    - Moved `PartAlignmentResult` to `PartAlignmentStepResult`, added new `PartAlignmentResult` type to hold a list of alignment step results.
    - Updated `visual_seeker` to match the new pattern for results & step results established by `part_alignment`.
    - Added `annotated_image` to `PartAlignmentResult` and `VisualSeekerResult`.
- Update the various `*_detection` modules to use the new lazy annotations feature. This ended up cleaning up a bit of code, and allowed removing `save_vision_timelines`/`save_timelines` arguments throughout `glimmer.pnp`, since lazy annotations along with the various `Result` classes make it much easier to handle that from calling code.

MachineIO:

- Export `MachineIOStub` from `glimmer.machineio`.

PhotonIO:

- Fixed up `photonio` test assertion to match the more specific error message introduced when we updated the exception messages.
- Updated `serial_gcodeio_connection_test` and `xgzp6857d_test` to use the new `time_stub` helper to avoid actual `time.sleep()` calls in tests, making their tests faster.

Simulator:

- Fixed issues that were causing tests to silently fail on Linux:
    - Removed `os.fsync()` usage in `pty_serialio.py` since it's invalid to use on a `pty`.
    - Fixed `background_shell.py` to properly re-raise exceptions from the background thread.
- Fixed simulator's `Nozzle.attach_part()` to use the tip's xy instead of the nozzle's xy.
- Added `ring-light` board and `SOT-353_SC-70-5` part, used for testing the `ring-light` job.
- Updated the visualizer to label nozzles in bottom view.

Vision:

- Added support for "lazy" image annotations. This allows using `img.timeline.add(annotation=callable)` to defer the CPU intensive task of creating annotation until they're actually needed.
- Added `FindNestedCirclesResult` to `nested_circles.py` to encapsulate the results of the nested circles detection to better take advantage of lazy annotations.
- Raised image comparison tolerance for tests to accommodate variance across platforms.

Common:

- Improvements to `SuspendResumeHelper`:
    - Changed `SuspendResumeHelper`'s initialization to take a `Coroutine` rather that using `start_task()`, this means `self._task` is never `None`, making much of the code easier.
    - Renamed introspection methods to better match asyncio counterparts (`done()`, `suspended()`, `complete()`, etc).
    - Added `suspend()` global function.
- Added new helpers:
    - Added `lazy_dict` with a dictionary that has lazily-evaluated values, this is used to implement lazy annotations.
    - Added `json_seq` module for JSON text sequence reading and writing, this is used by job reports.
    - Added `io_ext` with helpers for doing basic I/O operations like `write_text`, `append_text`, etc., this is used by job reports.
    - Added `glimmer.common.app_paths` module for wrangling application paths (`~/.config/glimmer`, etc)., this is used by settings, job reports, and other parts of the job that need to handle application data.
    - Renamed `glimmer.common.paths` to `glimmer.common.pathlib_ext` to better represent its purpose.
- Fixed up all `geometry` types to serialize via Pydantic even when `Any` and `serialize_as_any` are used.
    - Added pydantic support for `OBBox2` and `SpatialTransform` types.
    - Renamed `glimmer.common.pydantic` to `glimmer.common.pydantic_ext`.
    - Added `pydantic_ext.mixin_pydantic_custom_type_as_dict()` helper for wrangling custom type serialization with Pydantic.
    - Added `dataclasses_ext.fields_with_type_hints()` helper, this is used to get fully resolved type hints on dataclass fields. This is used by job reporting.
    - Added `pytest_time_stub` helper with `time_stub` pytest fixture, used to mock `time.sleep` and friends in tests.
- Other changes:
    - Fixed issue in `skia_test` where a failed color conversion was causing tests to fail on Linux.
    - Re-worked `glimmer.common.threading` classes to use `dataclasses`.
    - Changed `SettingsFile.get_section_as_model()` to throw an error if the section is not found and no default is explicitly set.

Client:

- Added top-level `GlDogfoodApp` element.
- Updated client stores to delay subscribing to RPCs until explicitly requested via `store.initialize()`, which is called by `GlApp`, this allows `GlDogfoodApp` and `GlApp` to better coexist peacefully.

Other:

- Switched from `hatch` to `nox` and `uv` for running package scripts. Hatch was lovely, but `uv` has improved to the point where it makes more sense for us to use it directly.
- Updated host dependencies.

## May 23rd, 2025

This sprint marks the start of our dive into _[dogfooding](https://en.wikipedia.org/wiki/Eating_your_own_dog_food)_- creating a vertical slice of Glimmer that we can use to run one of our own placement jobs. The new `glimmer.dogfood` package aims to pull together a functionally limited version of Glimmer's key functionality that can run placement jobs for the Lumen's ring light PCBs. This is, as expected, largely wiring up or reworking existing functionality and gluing things together. Parts of `PickAndPlace`, especially the recent `Job` stuff, were moved and repurposed for dogfood. The new code and functionality mostly focuses around "workflows": the "preflight" workflow for checking the job configuration before starting a job and the "flight" workflow for actually running the job one step at a time. This sprint culminated with a full test case that runs through both preflight and flight using the simulator and checks the resulting placements. The upcoming sprint will focus on job reports and creating "runner" for the dogfood app so that it can handle RPCs and such.

Dogfood:

- Started on `glimmer.dogfood` package, containing a purpose-built application for dogfooding along with supporting services.
- Created `DogfoodApp` class, intended to provide the key use-case actions for dogfooding.
- Created `JobConfig` along with `BoardConfig`, `PlacementConfig`, and `PartConfig` classes, which are used to load and represent the job configuration needed by `DogfoodApp`.
- Created `FeedersConfig` and `FeederConfig`, which are used to load and represented the configuration needed for `DogfoodApp` to use Photon feeders.
- Created `PhotonFeeders`, used by `DogfoodApp` to interface with `photonio` and Photon feeders.
- Created `PreflightWorkflow` for tracking the progress through various "preflight checks" needed before starting a job. Also created `PreflightWorkflowRunner` and `assert_prompt()` to help with running and testing the workflow.
- Integrated preflight workforkflow into `DogfoodApp` and added tests for running through the various steps (mechanical home, visual home, nozzle offset calibration, feeder check, board pose measurement).
- Started on `FlightWorkflow` for tracking progress through executing the job.
- Re-worked `job_simulation` into `flight_simulation`. Removed `job` and `job_test` files, as they've been superseded by `flight_workflow`. Updated `FlightSimulation` to use the simulator's photon part spawning instead of its own custom logic.
- Added test for `DogfoodApp` that does a full flight workflow and checks the placements.

Simulator:

- Updated the simulator's `Photon` and `PhotonFeeder` models to better reflect how individual feeders process and reply to commands.
- Wired up simulated photon feeder part spawning.

PhotonIO:

- Updated `photonio` to allow checking the packet header before decoding the rest of the packet, catching the edge case where the firmware sends an `InitializeFeederResponse` from `MOVE_FEED_FORWARD`/`MOVE_FEED_BACKWARDS` commands.

Pick and Place:

- Updated `PickAndPlace.calibrate_nozzle_offset` to return the last result from the `NozzleOffsetCalibrator`.
- Added `NozzleOffsetCalibrator.results` and `NozzleOffsetCalibrator.result` to allow consumers to introspect the results after-the-fact.
- Moved `job`, `job_config`, `job_simulation`, and `preflight_workflow` from `pnp` to `dogfood`.
- Removed the incomplete feeder support from `PickAndPlace`, for Dogfood we'll lift that up into the app level.
- Added a note about `Robot`s directly modifying pnp's settings.

Common:

- Added `glimmer.aio.suspend_resume.SuspendResume` helper. This is used for explicit continuations like those in `PreflightWorkflow` and `FlightWorkflow`.

Other:

- Moved `glimmer/__main__.py` to `glimmer/app/__main__.py`, and replaced `__main__.py` with a stub that imports `glimmer.app.__main__`.
- Added `assignment-in-assert` to the list of ruff lint ignores for tests, since it's a useful pattern for tests and we can be sure that Python won't elide the assertion expresssion in tests.

## May 9th, 2025

This sprint brought the first, rough signs of full pick-and-place **jobs** with a very hacky but working set of simulation-based tests against the `FTP` and `Hydrogen` boards. This is built on top of a massive overhaul of the simulator, which has been greatly expanded to support simulating boards, parts, and part grabbing and dropping, bringing the simulator much more closely in-line with a Real Machine. Improvements across the codebase include more simulation-based testing of `pnp`'s various bits along with small improvements to `geometry`, `common`, and `testing`.

Job:

- Started initial work on the concepts of a "job" and a "job processor" - a "recipe" for picking and placing parts onto boards and a means of executing. This is _extremely_ rough with mostly hard-coded and limited functionality, but it's a starting point!
- Roughly sketched out the data model needed by `Job`, added pre-baked jobs for FTP and Hydrogen test boards.
- Started building basic job processing functionality using the simulation. Added `JobSimulation` to handle common stuff needed to run and test with the simulator.
- Started on basic functionality to check the accuracy of simulated placements. Added initial `test_check_board_placements_consistency` to "test the test", making sure that checking _prefect_ placements doesn't introduce any unexpected deviation.
- Iterated on simulated FTP and Hydrogen placement jobs with `job_test.py`.

Simulator:

- Greatly re-factored the simulator to make it easier to use, test, and expand. All core logic has been moved into `simulator.models`, with `Lumen` being the top-level model for the simulation state. All of the various ways of interacting with the simulator have been pulled into distinct "shells":
    - `GCodeShell` handles talking to the simulator via GCode. This is the largest shell and it's made of what remains of the old `LumenSimulator.
    - `VirtualSerialShell` handles creating and listening to a virtual serial port for GCode and passing it on to the simulator. This is made from bits of the old `LumenSimulator` and `__main__`.
    - `BackgroundShell` handles spawning a `VirtualSerialShell` in a thread. This is made from bits of the old `fixtures`.
    - `CameraIOShell` implements the `CameraIO` interface and uses the visualizer to simulate the cameras.
    - `MJPEGStreamShell` uses the visualizer to pretend to be three `ustreamer` instances.
    - `RobotShells` provides high-level, fast interfaces for testing against the simulator without needing to go through the whole virtual serial setup. It's intentionally similar to the robots found in `PickAndPlace`.
- The simulator can now have boards and parts added to its workspace. These are rendered by the visualizer and can be used for spatial querying (for example, "which part is at {x},{y},{z}"?). This functionality is essential for testing board pose measurement, part alignment, and placement accuracy.
    - Boards are defined with a `board.toml` file describing their dimensions (width, height, origin) along with hand-crafted SVGs. `datum`, `ftp`, and `hydrogen` boards have been added.
    - Parts are defined with a `part.toml` file describing their dimensions (width, height, thickness, origin) along with pre-rendered top and bottom images. An initial library of 79 parts has been added which were generated from KiCAD's footprint and 3d model libraries. These include passives from 0402 up to 1210, common diodes, and various QFP, QFN, SOT, and SOP parts.
- The simulator can now simulate the nozzle grabbing and dropping parts. When the nozzle's vacuum is enabled, the simulator checks if a part is within vacuum pickup range of the nozzle tip and if so, attaches the part to the nozzle. Likewise, when the nozzle's vacuum is disabled, the simulator will detach the part from the nozzle, check for a board below it, and move it to sit top on of it. This allows us to test the entire pick, align, and place cycle and quantify total error and best-case accuracy.
- The visualizer can better approximate real cameras with new options for post-processing the images rendered by the `top` and `bottom` views. The most immediately useful one is `gamma`, which allows us to (grossly) approximate exposure. There are are options for `shot_noise`, `gaussian_noise`, and `speckle_noise`.
- The visualizer gained three new views in addition to the existing "top", "bottom", and "overview" views:
    - "board" view captures an image showing the full extents of given board within the workspace.
    - "profile" which shows the XZ plane at the nozzle's position. This shows the nozzle's z-height as well as showing any boards and parts within the plane. This is useful for visualizing part grabbing and dropping.
    - "multiview" which creates a composite of "top", "bottom", "profile", and "overview".
- The pytest fixtures used by `pnp` and `machineio` for testing have been overhauled to provide narrower, more useful, and faster ways of interacting with the simulator.
- The visualizer has been refactored into a scene graph-based renderer, making it easier to manage displaying different views of the simulator state.

Pick and Place:

- Improvements to testing:
    - Updated all simulation-related code and tests to work with the new simulator and visualizer, making the tests a bit easier to understand and work with.
    - Added custom pytest option `--save-debug-images` and associated fixture to allow controlling whether pnp's vision-based tests will save images during testing.
- Improvements to `PickAndPlace`:
    - Pulled out some common bits for creating a simulated pnp into `pnp_simulation.py::create_pnp_with_simulator`.
    - Expanded `pnp_simulation_test` with `test_pick`, `test_align`, `test_place`, and `test_pick_align_place`, using the simulator's new part grab/drop functionality.
    - Fixed camera settle time calculation in `pnp.capture_image()`
    - Set dwell times to zero for simulation tests to avoid unnecessary sleeping.
- Improvements to part detection and alignment:
    - Simulation-based tests have been expanded to include testing against a subset of parts built-in to the new simulator. Previously this was just tested against a single simulated `SOT-223` part. The tests have also been updated to check against the detected part's size, since the simulator now provides that information.
    - Changed `detect_part`'s `part_radius` parameter to `part_diameter_mm`, switching from pixel units to the more appropriate mm units.
    - Expanded the image timeline and annotations to include the preprocessed image and the search radius (`part_diameter_mm`) which helps when debugging detection failures.
    - Reduced the amount of simulated nozzle runout in `part_alignment_simulation_test` as it was a bit extreme.
    - Added gamma slider to `part_alignment_simulation_gui` to visualize how exposure impacts detection.
    - Added `part_detection_simulation_gui` for debugging.
- Improvements to board and part posing:
    - Board pose measurement is now tested using the new simulator's board functionality.
    - Decoupled `board_posed_placements` from `PickAndPlace` via a simple `ICapturePlacementsRobot` interface.
    - Added `BoardPosedPlacements.__get_item__()` and `__iter__()`, allowing it to be used mostly like a `dict`.
    - Added `PlacementPose.world_rotation()` along with tests.
    - Added default values for `PlacementInfo` fields.
    - Updated `PlacementPose.draw()` to allow specifying a custom `label`.
- Improvements to fiducial detection:
    - Fiducial results are now sorted by which ones are closest to the center of the image, making it more robust and predictable when multiple possible fiducials are found.
- Improvements to calibrations:
    - Reworked `pnp.calibration._test_helpers` into `pnp.calibration.simulated_robots`, added `BasicSimulatedRobot`, `SimulatedCameraRobot`, and `SimulatedNozzleRobot` that build off of `simulator`'s robot shells, reducing their complexity and scope.

MachineIO:

- Added `machineio.pty_serialio` with `VirtualSerialPort` and `VirtualSerialPortIO` which handle creating and using virtual serial ports using PTYs. This code was previously spread across the simulator.
- Updated `SerialGCodeIOConnection` to log the timeout duration when erroring due to a read timeout.
- Updated `lumen_motion_controller_simulator_test` to use the new simulator.

PhotonIO:

- Updated `photonio_simulator_test` to use the new simulator.

Vision:

- Modified vision's various image saving paths to enable automatic unique filenames.
- Modified `Drawing.draw_crosshairs()` and `Annotator.draw_crosshairs()` to support drawing rotated crosshairs.
- Added `vision.filters.add_camera_noise()`
- Added `sort_circles_by_distance_from_point_closest_first`

Geometry:

- Changed `BBox2` and `BBox3`'s `grow()` to behave like `OBBox2.grow()` such that the center is maintained and the overall size is increased by the given amounts. Previously, `grow()` would cause the size to increase twice the given amounts.
- Added `OBBox2.contains_point()` and `grow()`.
- Slightly cleaned up `OBBox2D.transform()` by using angle's `direction()` helper.

Common:

- Added `paths.UniquePath` helper class.
- Added `onfail`, a pytest fixture that runs callbacks only when a test fails.
- Fixed a bug in `dataclasses_ext.reset_fields()` where it didn't use `default_factory` correctly.

Other:

- Added `pytest-extraneous-scope-function` to our lint ignores, since it's more annoying than useful.

### April 25th, 2025

This sprint focused heavily on **testing** and code gardening with a specific focus on the things in `glimmer.pnp`. Tests for calibration and detection have been expanded and improved through significantly more use of the simulator, which has also seen several improvements. Capping it off is the beginnings of `pnp_simulation_test` which uses the full
`PickAndPlace` class against the simulator to test complex actions like visually homing and calibrating nozzle offsets, with goal of eventually simulating full pick, align, and place cycles.

Pick and Place:

- Started on `pnp_simulation_test`, using the full simulator stack to test `PickAndPlace`'s visual homing and nozzle offset calibration routines.
- Added `PickAndPlace.calibrate_nozzle_offset()` along with simulation tests.
- Added `PickAndPlace.place_posed_part()` and various smaller helper methods.
- Added `PickAndPlace.head_position()`, `nozzle_position()`, and `nozzle_rotation()`.
- Added `PickAndPlace.set_homed()`, `clear_homed()`, `set_xy_calibrated()`, and `clear_xy_calibrated()` for manually setting/clearing those flags.
- Added `save_timelines` option for `PickAndPlace.calibrate_xy()`.
- Updated `part_alignment_simulation` to account for the simulated nozzle now having an offset.
- Decoupled `BoardPoseMeasurer` from the `PickAndPlace` interface, allowing it to instead take a `seeker` argument.
- Added tests for `nozzle_offset_calibration`.
- Cleaned up some common interfaces and removed some redundant code in `pnp/calibration`.
- Pulled some common simulated robot bits into `pnp.calibration._test_helpers`.
- Expanded `bottom_camera_calibration_test` to include tests against the simulator.
- Added another test for `bottom_camera_calibration` that specifically checks the case of starting with a poor estimate of the camera's true position.
- Added tests for `nozzle_mark_offset_calibration`, expanded the simulator to support basic simulation of the nozzle mark process.
- Updated `nozzle_offset_calibration` to move the nozzle through its entire rotational range before calibrating the offset.
- Pulled common nozzle seeking logic from `bottom_camera_calibration` and `nozzle_offset_calibration` into `nozzle_seeker`.
- Added `fiducial_seeker` to match `nozzle_seeker` and wired up `PickAndPlace` to use that.
- Added `NozzleDetectorFn` and `NozzleDetector` to match similar `PartDetector`, `FiducialDetector`, etc.
- Re-worked how detection failures are handled, switching back to exceptions.
- Pulled `_preprocess_image` from `part_detection` into `image_processing`.
- Updated `part_detection` to use `image_processing.preprocess_image`.
- Updated `fiducial_detection` to use `image_processing.preprocess_image` and `find_nested_circles()`.
- Updated `nozzle_detection` to use `preprocess_image`, improving overall detection accuracy to >98% for all nozzles expect n75 (which still sits at 93%).

Simulator:

- Re-worked the visualizer's nozzle tip drawing to be more accurate by properly applying perspective.
- Added pre-drawn datum board, ftp board, m3 bolt head, and nozzle tip SVGs to `simulator/resources`.
- Updated the visualizer to use the datum board svg instead of manually rendering each element.
- Re-worked the simulator's state, pulled it into `simulator/state.py`, renamed it from `LumenSimulatorState` to just `SimulatorState`, pulled out `NozzleState` and `CameraState`.
- Added default left and right nozzle offsets for the simulator's visualizer.
- Updated `nozzle_runout_gui` to allow showing/hiding the part and debug markers.
- Removed `visualizer.Config`, rolled its fields into `SimulatorState`.

Machine:

- Added `IMotionController.set_homed()` and `clear_homed()` for manually setting/clearing the homed flag for axes.

Photon:

- Changed `PhotonIO.initialize()` to allow initializing a feeder using just the address by leaving the `uuid` unspecified.

Geometry:

- Replaced `Vec2D.create()` with a more capable `Vec2D.__init__()` along with a special metaclass to avoid unnecessarily creating instances when using `Vec2D(existing_vec2d)`.
- Updated `Angle`'s constructor to allow passing in an existing `Angle` instance for convenience.
- Added explicit `AngleOrDegrees` type, replaced instances of `Angle | float` with `AngleOrDegrees`.
- Changed `Circle.contains_circle()` to accept `TupleXYR` in addition to a `Circle` instance.
- Exposed `CircleLike` type alias.
- Updated `Matrix3` to allow setting perspective elements and updated `map_*()` methods to properly apply perspective if set.
- Dropped the `D` prefix from geometry classes, `Vec2D` -> `Vec2`, etc.

Vision:

- Renamed `group_circles_by_overlap` to `group_nested_circles` and fixed a bug where it only checked the largest circle in the group for nesting.

Canvas:

- Added `SkiaSVGImage`, which allows us to load SVGs and draw them directly to Canvases.
- Renamed `concentric_circles` to `nested_circles`, since that more accurately describes the functionality.

Other:

- Added `pyinstrument` to development dependencies.

### April 11th, 2025

This sprint focused on landing **part alignment**. It brings `PartAligner` along with a sizeable suite of tests including a set simulation-based tests that cover a large variety of situations. While not perfect or exhaustive, these tests show that the part alignment strategy appears to work quite well. I also did some initial testing on a real machine with live parts and the iterative alignment process appears to work well for a variety of different parts from QFP-48 down to 0402. As always, working on higher-level functionality lead to various improvements in underlying code, with `VisionImage`'s timeline seeing a significant upgrade.

With part alignment wrapping up for now, focus has now shifted towards readying `PickAndPlace` and friends for automated control. I've started with some code gardening such as improving the consistency between various detection modules and finally addressing the excessively tight coupling between the calibration modules and pick and place, which makes them far easier to test.

Pick and place:

- Added part alignment functionality:
    - Added `part_alignment` along with unit tests.
    - Added `part_alignment_simulation` and `part_alignment_simulation_test`, which exercises part alignment via the lumen simulator's visualizer.
    - Added `part_alignment_simulation_gui`, a small opencv-based gui for interacting with part alignment simulation.
    - Added `PartDetector` helper class that acts as a partial for `detect_part()`.
    - Added `PartAligner.result` and `PartAligner.chart_results()` helpers.
    - Fixed up a bug in `part_detection` where using `dataclasses.asdict()` was _not_ what we wanted, swapped it for `dataclasses_ext.shallow_asdict()`.
- Re-worked `visual_seek` to more closely match how `part_align` works, making it easier to test and re-use.
- Changes to `PickAndPlace`:
    - Updated `PickAndPlace` to calculate camera settle time based on how long its been since the last move.
    - Added `PickAndPlace.bottom_camera_pose`, `top_camera_pose`, `bottom_camera_position`, and fixed a case where `take_snapshot()` incorrectly applied the toolhead position to the bottom camera pose.
    - Added `PickAndPlace.create_fiducial_seeker()` and re-worked how it uses visual seek to match the new interface.
    - Added `pnp.set_camera_light()` and `set_camera_exposure()`.
    - Added `pnp.move_nozzle_to_bottom_camera()`
    - Re-arranged some stuff in `PickAndPlace` to make it a bit easier to read.
    - Initial pass at adding `PickAndPlace.align_part()`.
- Re-worked all `glimmer.pnp.calibration` classes to remove tight coupling on the `PickAndPlace` interface. The `*Calibrator` classes now use a simplified `IRobot` interface specialized for each one, allowing us to narrow down the large `PickAndPlace` to only the bits that are actually needed by a specific calibrator. This makes writing tests _far_ easier and more robust, which can be seen in `bottom_camera_calibration_test.py`. `pnp_calibration_robots` (not sure I love that name) was also added provide `PickAndPlace`-backed concrete implementations for the `IRobot` interfaces. These are intentionally very thin adapters.
- Improved consistency across the various `detector`s, factoring out the common `Result/Failure` pattern and putting
  annotations into the `Result` class.
- Updated all `pnp/vision` stuff to work with the new image timeline functionality.
- Use `capture_image` over `snapshot` throughout `glimmer/pnp` for consistency and clarity.

Vision:

- Re-worked `VisionImage`'s timeline features:
    - Pulled timeline-related code into a new `Timeline` class and module.
    - Simplified the timeline item types from `VisionImageCheckpoint` and `VisionImageAnnotation` to just `Checkpoint` and `Annotation`.
    - Simplified methods for interacting with the timeline, so now `image.timeline.add()` is the primary means of adding items.
    - Re-worked `_BaseVisionImage` into `_opencv_image.OpenCVBitmapImage`.
- Improved `Drawing` and `Annotator`:
    - Added `Annotator.draw_rotation_marker()` and changed default font to `bold`.
    - Fixed `AnnotatorStyles.label_font` being incorrectly marked as read-only.
    - Improved how `Drawing` handles transform-invariant properties and consistently applying drawing options.
    - Made `Drawing.path_arrow()` public.
    - Show OBB rotation in `drawing_test.test_draw_rotated_rect_rotations()`.
- Added image encoding methods (`encode()`, `save()`, etc.) to `ImageGridChart` to make it a little more convenient to use since you don't have to do `chart.canvas.save()` and so on.
- Added `VisionImage.create_empty()`.
- Updated `vision.features` to use the `numpy_ext` typed arrays.
- Changed `find_concentric_circles` to only create a checkpoint at the start if needed.

Simulator & visualizer:

- Turns out the nozzle actually _does_ rotate counter-clockwise, fixed that in the simulator and visualizer.
- Improved `Visualizer`:
    - Added separate method and flag for drawing debug markers.
    - Added `capture_bottom_image()` and `capture_top_image()` methods.
    - Made `Visualizer()`'s `config` argument optional.
- Added `nozzle_runout_gui.py`, which is an interactive way of visualizing the nozzle runout simulation.

Canvas:

- Implemented `arc_to`, `arc`, and `ellipse` for `SkiaCanvasRenderingContext2D`.
- Added `color.rgba_4f_to_hex()` and gave most color functions slightly better names.
- Use `slots=True` for internal `Canvas2DState`.

Geometry:

- Added `BBox2d.transform()`
- Added `Angle.normalize_45()` and re-worked other normalization methods to use the same underlying code.
- Added `CameraPosedValue.create_from_camera_space()` and renamed `from_image_space()` to `create_from_image_space()` for consistency.
- Added `tolerance` parameters to matrix introspection methods.

Common:

- Made paths reported by `image_diff()` relative to git root.
- Added `glimmer.common.resources.git_root()` and `relative_to_git_root()`.
- Added `dataclasses_ext` with some helpers for dataclasses.
- Added `numpy_ext` with pre-made type aliases for numpy arrays.

Other:

- Added `slow` marker for pytest into `pyproject.toml`.
- Added proper `cwd` for host's debug in `.vscode/launch.json`
- Changed usage of `img` in parameters and function names to be consistently `image`.

### March 28th, 2025

This sprint marked the beginning of extending part _detection_ into **part alignment**. To that end, the simulator and its visualizer were greatly expanded to support generating synthetic images of the nozzle with a part attached - including simulated nozzle tip runout and pick inaccuracy. Initial proof-of-concept part alignment shows promising results against synthetic images (that code has yet to be committed). This sprint also saw vast improvements to the `geometry` (née `math`) module, with new features, more consistent interfaces, and better, more consistent string formatting. Vision's `Annotator` saw its core drawing code split out into a separate `Drawing` class that's easier to re-use and test in isolation, which is subsequently used to grant the simulator's visualizer more functionality.

Geometry:

- Consolidated geometry-related code:
    - Renamed `glimmer.common.math` to `glimmer.common.geometry`.
    - Moved `glimmer.vision.homography` to `glimmer.common.geometry.homography`.
    - Moved `glimmer.vision.spatial_transform` to `glimmer.common.geometry.spatial_transform`.
    - Moved `glimmer.vision.camera_pose` to `glimmer.common.geometry.camera_pose`.
    - Moved `Circle` from `glimmer.vision.circles` to `glimmer.common.geometry.circle`.
- Added new features:
    - Added `geometry.scalar` with `format_scalar()`, an extension of Python's float formatting that uses `numpy` for better control over float formatting.
    - Added `geometry.string_formatting` for handling string formatting consistently across geometry classes.
    - Updated `Vec2D`, `Vec3D`, `BBox2D`, `BBox3D`, `Angle`, `Circle`, `Matrix3`, and `OBBox2D` to use new, common string formatting.
    - Added `Angle.direction()`.
    - Added `BBox2D.create_from_center_and_size()`.
    - Added `BBox3D.xy`.
    - Added `Matrix3.map_vector()` and `Matrix3.map_direction()`.
    - Added `Matrix3.is_nearly_identity()` and expanded the tests for `Matrix3.inverse()`.
    - Added `OBBox2D.transform()`.
    - Added `OBBox2D.normalized_45()`.
    - Added `TupleXY` type.
- Fixed bugs:
    - Fixed a bug in `Angle.distance()` that showed up when mixing degrees and radians.
    - Fixed bug in `BBox2D.size()` and `BBox2D.center()`.
- Cleaned up and refactored code:
    - Moved shapely and opencv-specific geometry code into isolated modules.
    - Added explicit tests for `nan` and `inf` in `format_scalar()` and cleaned up some instances of using `z` instead of `v` for the format type.

Vision:

- Separated drawing code from `Annotator` into new `Drawing` class.
    - Added `vision.drawing.Drawing` along with tests. This pulls out some of the lower-level drawing code out from `Annotator` and makes it easier to test and re-use.
    - Updated `Annotator` to use the new `Drawing` helper and cleaned up a bit of the code.
    - Fixed up code in `glimmer/vision` to use the new, slightly changed `Annotator` interface.
    - Updated `Drawing.draw_grid()` to work with both finite and infinite grids.
- Fixed bugs:
    - Modified `find_contours()` to use a contour's convex hull to determine the centroid, since OpenCV will sometimes fail to return a correct centroid for a contour.
    - Fixed up incorrect handling of `...` argument in `Annotator.draw_grid()`.
    - Updated `VisionImageAnnotation` and `VisionImageCheckpoint`'s `save()` function to behave like `IImageBitmap.save()` except when `with_label=True` is passed, in which case, it adds the label to the filename.
- Improved documentation:
    - Added a note about how `iterations` works for `morph_open()`.
- Improved tests:
    - Updated `drawing_test.test_draw_rotated_rect_rotations` to check normalized rects as well.
    - Updated `test_draw_rotated_rect_marker_transformed()` to show direction of rotation.

Pick and Place:

- Initial pass at wrapping up the disparate part_detection pieces into `detect_part()`.
- Fixed up part and nozzle detection validation to use camera-space values for comparison between actual and expected results, removing the hacky image-space nonsense.
- Fixed up formatting and reference images for nozzle and fiducial detection tests.
- Fixed up false-positive type issue in `nozzle_and_part_exposure_validation.py`.

Simulator:

- Updated `visualizer` with the ability to draw a scene from the bottom camera's point-of-view, including the nozzle, nozzle runout, and a part (SOT-223).
- Expanded `LumenSimulatorState` to include various bits of data and helpers for the visualizer.
- Updated the simulator's visualizer to use the new `Drawing` helper.

Other:

- Update host dependencies.
- Fixed up some minor lint/typing/deprecation issues identified after updating dependencies.

Common:

- Fixed `image_diff`'s "diff" and "highlight" outputs, previously they typically had the alpha channel set to 0.
- Removed now unused `rich_repr_as_repr` helper.

### March 14th, 2025

This sprint focused on implementing and validating part detection which has also brought new features and improvements across various aspects of the codebase. Part detection is now by far the most extensively tested vision algorithm and is working reasonably well against ground truth datasets. The next step is to finish cleaning up the code interface and move on to _part alignment_, where machine motion becomes involved in iteratively aligning the part.

Part detection:

- Implemented basic part detection that performs reasonably well against our ground truth datasets. The approach involves pre-processing the image and thresholding to the bright pixels before using either contour or corner detection to find the part's position and orientation. The current method can operate with zero knowledge but performs better when it knows the maximum radial size of the part.
- Added several ground truth datasets for testing and evaluating part detection:
    - `parts` containing pictures of various parts taken from production Lumen machines at Opulo.
    - `parts-2` containing pictures of various parts taken from Thea's V3 Lumen.
    - `part-exposure` containing pictures of a handful of parts taken at a range of exposure times on Thea's V3 Lumen.
    - `nozzle-exposure` containing pictures of the n045 nozzle taken at a range of exposure times on Thea's V3 Lumen.
- Added `nozzle_and_part_exposure_validation.py` script for testing part and nozzle detection over different exposure levels.

Pick and Place:

- Fixed up `fiducial_detection_validation` to use new `CameraPose` helpers.
- Updated `nozzle_detection_validation` to use `ground_truth` over its ad-hoc helpers.
- Updated `nozzle_detection` to crop the image, making it a bit faster and better.
- Fixed a few cases of tricky use of image-space results from cropped images.

Vision:

- Added `ground_truth` module which contains helpers for doing _ground truth testing_ - evaluating the performance of vision algorithms against a known, human-annotated dataset. This type of testing is critical for tuning part, nozzle, and fiducial detection.
- Added image cropping support via `VisionImage.crop_xywh()`, `CameraPose.crop_xywh()`, etc. helpers. Cropping an image will re-calculate the camera pose to match the newly cropped region. Working on cropped images makes most of our vision algorithms perform better and faster.
- Added `ImageGridChart` which helps with creating 2D grid charts of images with axis and cell labels. This is used by `ground_truth` and friends to visualize inputs, results, and other information about image datasets.
- Re-worked how `VisionImage` handles its "timeline" of annotations and checkpoints. It's now a bit simpler and it's also now possible to save the entire timeline as a single image using `image.save_timeline()` which uses `ImageGridChart`.
- Added new filters to support part detection experiments:
    - `threshold_binary()` for simple binary thresholding.
    - `threshold_distribution()` which thresholds based on the brightest pixels in an image.
    - `histogram()` for getting the luminance histogram of an image.
- Added and subsequently removed image masking functionality, as cropping ended up being easier to work with. Included here for posterity.
- Added `Annotator.draw_histogram()`.
- Updated `annotation_test`'s zoomed-in reference images due to Canvas2D now having higher-quality image scaling.
- Added `VisionImage.name` property, which just lets us optionally attach a name to a vision image.
- Added `CameraPose.create_from_tomldata()` and `to_tomldata()` to help with loading/saving camera poses to TOML files and removed ad-hoc `load_camera_pose_from_tomldata()` helpers.
- Fixed bug where we were not handling the case where `cv2.imread()` can return `None` if couldn't find the image file.
- Fixed a bug in `_opencv_image` where converting from RGB to RGBA would fail because the `COLOR_RGB2RGBA` enum resolves to `0` and we were checking `if code` instead of `if code is None`.

Math:

- Added `Angle.flip_handedness`

Common:

- Added `colormaps.map()` for mapping many values to a colormap.
- Fixed up an issue in `glimmer.common.resources` where paths with leading `/` wouldn't be resolved correctly, also replaced usage of `inspect.stack()` with the significantly faster `sys._getframe()`.
- Added `itertools_ext` with some small helpers for working with iterators, including `interleave()`, `intersperse_even()`, and `intersperse_odd()`.

Canvas2D:

- Changed `SkiaCanvasRenderingContext2D.drawImage()` to use linear filtering instead of nearest-neighbor, improving the appearance of scaled images.
- Changed `SkiaCanvas.from_image()` to use a far more efficient implementation that avoids unnecessary copies.
- Changed `SkiaImageBitmap()` to use a slightly more efficient means for converting from BGRA to RGBA when necessary.
- Added `skia.measure_text()` helper for measuring text without needing to create an entire canvas.
- Fixed `SkiaCanvasRenderingContext2D.rotate()` to convert the angle from radians to degrees before passing it along to Skia, since Skia expects degrees.
- Fixed a bug where `create_blank_image_data()` would fail on `str` colors.
- Added `TextMetrics` to `canvas2d.__all__`.

Other:

- Disabled ruff's `eradicate` rules, since they were more annoying than useful and removed some now unneeded `# noqa: ERA` comments.
- Updated host dependencies `ruff`, `pyright`, `aiohttp`, and `pytest`.

### February 28th, 2025

This sprint focused on prototyping part detection and laying the foundational code needed to support it, starting with a hand-annotated ground truth dataset for testing and validating the performance of whichever implementation(s) we decide to put together. The new `OBBox2D` class provides a way to represent an oriented bounding box (rotated rectangle), which is what part detection ultimately needs to figure out. A slew of new vision-related code for filtering and feature detection were added during part detection prototyping, and improvements to annotation were made to support visualizing results. The prototype part detection code hasn't been committed yet, but is showing promising initial results, with 95%+ accuracy across the reference dataset.

Math:

- Added `OBBox2D` for representing rotated rectangles, this also brought in a dependency on the `shapely` library.
- Improved `Angle`, allowing it to keep track of its internal value in radians or degrees to reduce floating point error creep when operations are done on degrees. Added additional functionality with `Angle.sincos()`, `normalized_180()`, `normalized_90()`, and `__abs__()`.
- Updated `BBoxBase`, `VecBase`, `Angle`, and `Matrix3` to have better `__repr__`, `__str__`, `__format__`, and `__rich_repr__` implementations, making it easier to read when `print()`ed.
- Renamed `Vec2D.rotated()` to `rotate()` to better match similar methods.

Pick and Place:

- Reworked `BoardPosedPlacements` and parts of `PlacementInfo` into `PlacementPose`, which better encodes information about a single part's placement and added several tests.
- Moved calibration-related modules into a new `calibration` subpackage.
- Moved pnp-specific vision code (finding fiducials, marks, etc.) into a new `glimmer.pnp.vision` subpackage.
- Added dataset `/v3/bottom-camera/parts` containing a selection of manually-annotated images of various parts taken from the bottom camera. This will be used to test part detection.

Vision:

- Improved `Annotator` with new functions for drawing rectangles (`draw_rect()`, `draw_rotated_rect()`) and more flexible circle drawing (`draw_circle()`, `draw_circle_marker()`).
- Added new filter method `edge_preserving_filter()`, `threshold_otsu()`, and `threshold_adaptive_otsu()`.
- Added new `morphology` module with basic morphology operations.
- Added new feature detection methods `corners_shi_tomasi()`, `corners_harris()`, and `corners_subpix()`.
- Moved `get_camera_pose` to `CameraPose.ensure_camera_pose()` matching established pattern from `Timeout.ensure_timeout()`.

Common:

- Improved `colormaps` with fixes to `normalized()`'s clipping behavior and new `reverse` parameter to all functions.
- Added `glimmer.common.rich.rich_repr_as_repr()` helper.

Canvas:

- Fixed an issue in `stack_images()` where it didn't calculate the size correctly.

Other:

- Consistently use `create_*` over `make_*` for named constructors and factory functions.
- Updated `host/.gitignore` to ignore all image files that are direct children of the host directory.
- Added a few terms to the cspell dictionary.
- Fixed up some long-winded imports.

### February 14th, 2025

Following the exciting energy of the previous sprint accomplishing basic pick and place cycles, this sprint focuses on refinement and iteration. Settings has been overhauled and simplified, with a single point for loading and saving in `GlimmerSettings` which means that both `leash` and `app` share the exact same code paths for settings. Vision's `Annotator` gets a massive overhaul which makes it far easier to use across _world_, *camera, and *image* space and even with custom coordinate spaces, which makes visualizing and debugging what the machine and code are doing much better. Meanwhile, Pick and Place picks up *nozzle offset calibration\*, which handles (re-)calibrating the nozzle tip offset using the bottom camera position as the reference dimension. Finally, Canvas picks up better text rendering courtesy of newly exposed APIs in `skia-python` and the host's dependencies were all updated to the latest version.

Vision:

- Overhauled `Annotator` to more easily and consistently draw across many different coordinate spaces. Annotations are now scale- and rotation- invariant, making them easier to distinguish when zooming, scaling, and rotating.
- Added `HasCameraPose` type for classes like `VisionImage` and `Annotator` that have a `.camera_pose` property.
- Added `Annotator.draw_reticle_marker_px()` and `draw_reticle_marker()`.
- Fixed `test_draw_arrow_px()` to match reference image again.
- Moved some common logic for loading camera pose from tomldata to `_test_helpers.load_camera_pose_from_tomldata()`.
- Fixed `nozzle_detection_test` to not save images unnecessarily.

Settings:

- Added `glimmer.app.settings` and `GlimmerSettings` for loading settings for the whole app, updated `App` to load settings at startup and pass them through the workers.
- Re-worked `cameraio` around new settings pattern - it now accepts a `settings: CameraIOSettings` parameter instead of trying to load/save settings directly.
- Re-worked `lumen_machineio` around new settings pattern - it now accepts a `settings: LumenMachineIOSettings` parameter instead of trying to load/save settings directly.
- Re-worked `pnp` around new settings pattern - it now accepts a `settings: PickAndPlaceSettings` parameter instead of trying to load/save settings directly.
- Moved `glimmer.settings` to `glimmer.common.settings_file`, simplified it by removing the `globals` interface.
- Added `settings.get_section_as_model()` and `settings.update_section_from_model()` helpers.
- Renamed `LumenMotionControllerConfig` to `LumenMotionControllerSettings`.
- Updated `leash` to use `GlimmerSettings`.
- Added `Lumen.settings` for leash so it's a bit easier to get the loaded settings when using leash.

Pick and Place:

- Added `nozzle_offset_calibration`, which handles calibrating the nozzle offset using the bottom camera position as the reference dimension.
- Re-worked `placements.py` into `BoardPosedPlacements` and added several tests.
- Added `BoardPose.position` and `.rotation` along with tests.
- Removed unused code in `backlash_measurement.py`.
- Renamed `nozzle_offset_calibration.py` to `nozzle_mark_offset_calibration.py`.
- Added notes about calibration dependencies in `bottom_camera_calibration` and `nozzle_mark_offset_calibration`.
- Added `NozzleSettings.pick_z` and `place_z`.

Canvas:

- Added `stack_images()` helper.
- Implemented line cap and line join for `skia`.
- Renamed `canvas2d.PathLike` to `FSPathLike` to avoid ambiguity with (vector) `Path`s.
- Reworked `SkiaCanvasRenderingContext2D` text rendering using newly available `skia-python` APIs, properly implemented support for `text_align` and `text_baseline`.
    - Moved all text rendering/layout logic into a dedicated `_TextRendering` class.
    - Added a `_TextRendering` singleton instance to reduce the overhead of loading fonts for every canvas created.
    - Utilize `skia.textlayout.TypefaceFontProvider.New_Custom_Directory()` to provide Skia with a directory of fonts instead of relying on a single font.
    - Added individual font files for `Noto Sans`, `Noto Emoji`, `Noto Sans Math`, and `Noto Sans Symbols`.
    - Removed old `notosans-notosansmath-regular.ttf` font.
    - Added visual test for text rendering, including explicitly testing for unicode symbols that we use (math symbols, etc.)
- Fixed `SkiaImageBitmap` not preserving alpha when being created from image data.

Math:

- Added `Vec2D.rotated()` and updated `Vec2D.__init__()` to work with numpy arrays.
- Added `BBox2d` `left`, `top`, `right`, `bottom`, and `corners`.

Testing:

- Updated `image_diff` to handle differently sized images appropriately.

Machine:

- Updated `SerialIOStub` to raise an `OSError` after `close()` is called so that the reader thread can be properly woken up during `read()`.

Other:

- Replaced instances of `location` with `position` across the host codebase to be more internally consistent and also consistent with similar programs (like Klipper and Marlin).
- Replaced instances of `location` with `position` in the client codebase to match the changes on the host.
- Updated host test dependencies:
    - `pyright` from `v1.1.391` to `v1.1.393`
    - `pytest-aiohttp` from `1.0.5` to `1.1.0`
    - `pytest-asyncio` from `0.25.0` to `0.25.3`
    - `ruff` from `0.8.3` to `0.9.4`
- Updated host dependencies:
    - `aiohttp` from `3.11.10` to `3.11.12`
    - `opencv-contrib-python-headless` from `4.10.0.84` to `4.11.0.86`
    - `pydantic` from `2.10.3` to `2.10.6`
    - `skia-python` from `132.0b11` to `134.0b12`
    - `loglady` from `2024.11.29"` to `2025.2.7`
- Updated ruff target version to `3.13` and fixed a few small lint issues that it revealed.
- Updated `pyproject.toml` to allow hatch to use `uv` for installing packages, and explicitly disabled hatch's built-in `test` and `fmt` environments since they aren't quite right for us.
- Re-formatted files using ruff's new formatting rules.
- Removed `experimental/` directory.
- Moved fonts from host source tree into `/third_party`
- Updated `third_party/checker.py` to print the status of successful items.
- Added Noto Sans Math font to `/third_party`

### January 31st, 2025

This sprint closed in on the goal of doing a full pick and place operation, notably adding `BoardPose` for triangulating a board's true position by measuring fiducials. With this in place, it's possible to have Glimmer perform basic pick and place cycles, with major caveats - the pick location is fixed, no bottom vision is used to better align the part, no part on/part off detection is used, etc. Still, it's huge to see the whole thing come to life and _do the thing_! Other highlights from this sprint include basic backlash mitigation and improvements to `vision` and `math`.

Pick and Place:

- Overhauled `backlash_measurement`, improved measurement methology, and added visualization.
- Added initial pass at `BoardPose`.
- Added incomplete `board_pose_measurement` and `placement_info` to `pnp`.
- Added optional `annotate_pose` argument for `PickAndPlace.take_snapshot()`, making it a little easier to snap quick pictures of the machine's position.
- Increased the default camera settling time to `2s`.
- Added `pick_dwell_time` and `place_dwell_time` to `PickAndPlaceConfig`.
- Added basic tests for `placement_info`.
- Added `snapshot_placement()` and `snapshot_placements()`.
- Updated `PickAndPlace.take_snapshot()` to populate the `VisionImage`'s `camera_pose`.
- Updated various bits of `pnp` to use `VisionImage.camera_pose` where needed.
- Added `BoardPose.annotate_placement()` along with a test.
- Moved `BoardPose.annotate_placement()` to new `pnp/placements.py`.
- Updated various bits of `pnp` to use the new `VisionImage` checkpointing interface.

MotionIO:

- Added basic `OneSidedBacklashCompensation` along with tests.
- Integrated backlash compensation into `LumenMotionController` and added simulator-based tests.

Simulator:

- Added `LumenSimulator.record` and `LumenSimulator.history` to allow for explicitly asserting simulator state modifications in tests.

Leash:

- Added `ConsoleJogger`.

Vision:

- Added `CameraPose` shortcut methods `camera_to_world()`, `world_to_camera()`, `camera_to_image()`, `image_to_camera()`, `world_to_image()`, and `image_to_world()`.
- Added `CameraPose.with_position()`.
- Updated `SpatialTransform.create()` to allow passing either `forward` or `reverse`.
- Fixed `Annotator.draw_label()` to not require `color=` keyword argument.
- Updated `VisionImage.save_*()` methods to use `PathLike`.
- Re-worked `VisionImages` checkpointing to split checkpoints and annotations, making more efficient use of memory and avoiding saving/displaying duplicate checkpoints just for an annotation.
- Updated `VisionImage` to accept an optional `CameraPose`, allowing the image itself to keep track of the camera pose it was taken with.
- Updated `VisionImage.camera_pose` so that it's never `None`, it'll create a passthrough pose if needed.
- Updated various bits of `vision` to take advantage of `VisionImage.camera_pose`.
- Updated various bits of `vision` to use the new `VisionImage` checkpointing interface.
- Split opencv-specific code from `vision/image.py` to `vision/_opencv_image.py`.
- Moved `mat_encode_from_colorspace()` and `mat_save_from_colorspace()` to `_opencv_image.py`.

Math:

- Added `Vec2DLike` and `Vec2D.create()` to make it a little easier to deal with mixing `tuple[float, float]` and `Vec2D`.
- Updated `Matrix3.map_point()` overloads to support passing through positional arguments.
- Added `Matrix3.make_rect_to_rect()` along with tests.
- Fixed `BBox2D`'s corners to make sense in typical Y-down space.

Canvas:

- Changed `skia.CanvasRenderingContext2D.clear_rect()` to use Skia's special "clearRect" paint.
- Fixed return value of `skia.CanvasRenderingContext2D.get_transform()`.

Other:

- Added some more temporary image files to ``.gitignore`
- Removed some now unneeded `pyright: ignore` directives.
- Fixed up some small typos.

### January 17th, 2025

This sprint brings bottom camera calibration and a delightful bundle of improvements to the fundamental math and vision code. `Matrix3` has been re-built much, much better and the new `CameraPose` makes it far easier to juggle our various coordinate spaces. New validation tests for nozzle and fiducial detection run against hand-annotated datasets to verify their accuracy and prevent regressions. Though it didn't make the cut, board triangulation and pose calculation are underway and is built on the same foundational pieces as bottom camera calibration.

Math:

- Completely reworked `Matrix3` to be easier to use, more consistent, and more flexible:
    - `Matrix3` is now immutable.
    - `Matrix.__init__()` now allows zero-copy construction from `np.ndarray`.
    - `Matrix.make_*()` named constructors replace old `identity()`, `translation()`, and `rotation()` methods.
    - `make_rotation()` supports a `pivot` point.
    - `make_rotation()` now only does rotation in clockwise direction, matching matrix operations across other libraries.
    - `from_column_major()`, `to_column_major()`, `to_affine()`, and `from_affine()` added to make it easier to convert to other matrix representations, such as for Canvas, Skia, and CSS.
    - Added explicit `concat()` method, `__matmul__` / `@` is now an alias to it.
    - Added explicit `map_point()`, `map_points()`, and `map_radius()` methods.
    - Added more comprehensive tests.
- Updated `Angle` to use `numpy` types and updated tests to check results with a tighter tolerance.
- Changed `Matrix3.make_identity()` to cache the identity matrix, since there's no need to re-create it every time.
- Updated `Vec2D.is_close()` to have a sensible default for the `abs` tolerance argument.

Vision:

- Added `CameraPose` and `CameraPosedValue` which can can represent the entire transformation stack from world space to image space.
    - Added `vision.homography` along with `lowlevel_estimate_affine_2d()` and tests.
    - Updated `vision.circles` to use `CameraPose` over `CameraTransform`, added `CameraPosedCircles`.
    - Updated `fiducial_detection`, `nozzle_detection`, and `nozzle_mark_detection` to use to use `CameraPose` over `CameraTransform`.
    - Updated `_test_helpers` to use `CameraPose` over `CameraTransform`.
    - Removed `camera_space` / `camera_transform`.
    - Added `vision.spatial_transform`, a helper for holding forward and reverse transformation matrices.
- Added `concentric_circles` along with tests, pulling out the core code used by `nozzle_detection` so it can be used for other purposes.
    - Added `group_circles_by_overlap()`, `sort_circles_largest_first()`, and `check_circle_contains_circle()`.
    - Added `canny_edge_auto_threshold()` along with tests.
- Improvements to `nozzle_detection`:
    - Exposed and tuned parameters for `detect_nozzle()`, improved performance against `n08` and `n14` datasets.
    - Updated `nozzle_detection` to use `concentric_circles`.
    - Updated `detect_nozzle()` to handle case where no nozzle is detected, added test as well.
    - Added note about the origin of the magic numbers in `nozzle_detection_validation_test`.
- Switched fiducial detection to using the `concentric_circles` method instead of hough circles and added validation tests.
    - Added `datasets/v3/top-camera/homing-fiducial/sweep-x/`
- Added `mangle_image()` to `_test_helpers` and updated validation tests to also test against "mangled" images.
    - Added `adjust_gamma()` and `rescale_intensity()` filters needed by `mangle_image()` along with basic tests.
- Fixed issue where `VisionImage` would sometimes save with blue and red channels swapped.

Pick and Place:

- Improvements to `bottom_camera_calibration`:
    - Updated to use the new `detect_nozzle`, `CameraPose` and `estimate_affine_2d()`.
    - Use `move_nozzle()` instead of `move()` (oops).
    - Pass negative offset to `VisualSeeker`, since the camera is fixed and the subject is moving instead of the other way around.
    - Cleaned up various bits, improved variable names, and added better logging.
    - Added basic tests.
- Added and renamed some motion-related methods in `PickAndPlace`:
    - `move()` -> `move_xy()`
    - `uncalibrated_move()` -> `move_xy_uncalibrated()`
    - `move_nozzle()` -> `move_nozzle_xy()`
    - Added `move_xy_relative()`
    - Added `move_nozzle_xy_relative()`
    - Added `move_nozzle_z_relative()`
    - Added `rotate_nozzle_relative()`
- Updated `PickAndPlace.home()` to zero the nozzle rotational axes as well.
- Added initial version of `backlash_measurement` for measuring positional accuracy and repeatability.
- Added small test program to `nozzle_offset_calibration`.
- Improvements to `CameraConfig`:
    - Use `CameraPose` over `CameraTransform`.
    - Added `settle_time` and raised default camera settle time from `200ms` to `800ms`.
- Added `ftp-top.pos` resource.

Canvas2D:

- Implemented `stroke_text()` and `measure_text()` for Skia canvas2d.

### January 3rd, 2025

This sprint builds on and refines the work from the previous sprint, with the highlight being the first full implementation of nozzle detection. Moving the experimental contour-based nozzle detection into `glimmer` also lead to big improvements across `vision`, `canvas2d`, and `resources`. Vision gains contour finding, image checkpointing, better camera space interfaces, and better Jupyter integration. Canvas2D gains better interfaces and helpers for wrangling images. Resources provides easy resolution of file paths needed by packages and tests, and the new `/datasets` directory gives us a central spot to put all of our test and validation data into.

Vision:

- Added `nozzle_detection`, which implements detection via concentric circle analysis.
- Added manual reference datasets for the images of all nozzle sizes.
- Added initial version of `nozzle_detection_validation` to check nozzle detection performance against known datasets.
- Moved fiducial detection and nozzle mark detection out of `pnp` and into `vision` and added tests.
- Added `vision.features.canny_edge()` along with a basic tests.
- Added `vision.contours` along with tests for finding contours.
- Added _checkpointing_ to `VisionImage`, which allows keeping track of previous versions of an image and its annotations as it moves through a vision pipeline.
- Added `filter_circles_remove_similar_keep_smallest()` and `filter_circles_reject_outliers_by_distance()`.
- Re-worked `CameraSpace` to introduce `SupportsCameraTransforms` and `CameraSpaceValues`. This lifts the pattern used by `ImageSpaceCircle`/`WorldSpaceCircle` into a generic pattern that can be re-used across various geometric features.
    - Replaced `ImageSpaceCircle`/`WorldSpaceCircle` with a single `Circle` class, which is a subclass of `tuple[float, float, float]`.
    - Updated `fiducial_detection` and `nozzle_mark_detection` to use new `CameraSpace` and `Circle` patterns.
- Renamed `IHasAnnotate` to `SupportsAnnotate`.
- Added `vision/_test_helpers.py` to hold some of the common bits found across vision tests.
- Removed unnecessary `copy()` in `find_circles_with_known_diameter()`.
- Fixed an issue where annotating a `CameraSpace` with low pixels/mm (such as when using passthrough) would produce a super dense grid.
- Added Jupyter notebook features for `VisionImage` and `VisionImageCheckpoint`, making it easier to view and understand vision operations.

Canvas2D:

- Changed `skia` canvas2d implementation to use a single, bundled font for now, since finding fonts consistently across linux/mac/github actions is a pain.
- Re-worked interfaces for `IImageBitmap` to make working with, implementing, and understanding Image-like classes a little easier:
    - Renamed `IHasImageData` to `SupportsImageData` and split functionality into additional helper interfaces `IImageBitmapCreator`, `SupportsImageEncoding`, and `SupportsToImage`.
    - Removed `load()` and `create()` from `IImageBitmap` and introduced `IImageBitmapCreator` to specifically hold these methods. This makes it easier to write `IImageBitmap` classes that don't necessarily support loading/creating images.
    - Added helper mixins `ImageEncodingMixin`, `ImageEncodingWithToImageMixin`, and `BaseImageBitmap` which makes implementing these different interfaces much easier.
    - Added `ImageBitmap.to_data_url()` and switched over `encode` & `save` to use mime-type like the HTML standard.
- Re-worked the `image_grid()` Jupyter notebook helper.
    - Dropped `ipywidgets` in favor of just HTML.
    - Renamed `image_grid()` to `display_image_grid()`.
    - Changed `display_image_grid()` to support passing in a list or dict of images, where the dictionary version provides labels.
    - Broke out some core pieces of `display_image_grid()` into helpers `display_image()`, `display_image_from_data_url()` and `display_figure()`.

Testing:

- Updated `assert_images()` to accept `"auto"` as the expected image, which will automatically resolve to `./resources/{module name}.{test name}.webp`. Updated `vision`, `cameraio`, and `canvas2d` tests.
- Raised default `assert_images` tolerance to 5, since even slight differences in systems can lead to a few pixels out of place here or there.
- Updated Pyright configuration to use Python `3.13`.
- Updated host GitHub Actions to use Python `3.13` and checkout git-lfs files.

Common:

- Added `glimmer.common.resources`, intended to combine `testing.resources`, `testing.datasets`, and `importlib.resources`.
- Moved all data files to `/datasets`
- Added `common.paths` with `sanitize_filename()`, `sanitize_path_name()`, and `first_existing()` helpers.
- Use `SupportsFloat` over `float` in `Vec2D`/`Vec3D`'s constructor.

### December 20th, 2024

The last two weeks have been focused on **measurement and calibration**, specifically, calibrating the critical dimensions of the machine needed to perform basic pick and place operations. We're already able to measure the homing fiducial and calibrate the machine's X/Y motion, so the next two calibrations on my radar is the _nozzle top camera offset_ and the _bottom camera position_.

For _nozzle top camera offset_, I've added `NozzleOffsetCalibration` which handles calibration via a "mark-and-measure" strategy. It has the user apply ink to the nozzle tip and then uses the tip to mark a piece of masking tape. The top camera then measures the mark to refine the nozzle's offset. This is working well in tests with the actual machine.

For _bottom camera position_, we've got a different challenge. We need to figure out the camera's position _and_ rotation in machine space, since small misalignments can cause issues when measuring and aligning parts. My current thinking is to use the nozzle to indirectly measure the camera's properties. The theory is:

- We can figure out the camera's position by doing a visual seek to the nozzle tip.
- Rotation and pixels/mm can be figured out by by taking a series of images of the nozzle tip, detecting their location, and determining an homography between camera space and machine space. The homography yields us a "camera matrix" with we can use to freely translate between machine and camera space.

Sounds easy enough, but the challenge is in detecting the nozzle tip. The nozzle appears to the camera as essentially a series of concentric circles, which happens to be the worst-case scenario for the naive Hough Circle Transformation approach. I've been working on a different approach using contours that's showing promising results, but it's not quite ready- what I have so far is in the `via_contours.ipynb` notebook.

Beyond researching and experimenting with various calibration and machine vision techniques, this spring also brings some significant improvements to aspects of the codebase. Highlights include a much improved `glimmer.vision` and `canvas2d` along with upgrading to Python 3.13. Taking the time to implement `leash` last spring has paid dividends as it's enabled me to more easily iterate on vision ideas and capture reference images for offline analysis.

Canvas2D:

- Added `canvas2d.internals.create_blank_image_data()` helper.
- Added `IImageBitmap.create()` for creating a blank image of a given size.
- Changed `assert_images()` to accept `IHasImageData` types.
- Added `glimmer.common.canvas2d.ipython` with `image_grid` helper for notebooks.
- Added `labels` argument to `ipython.image_grid()`, which lets us label each image when we use the image grid helper.
- Added some docstrings to `canvas2d/internals.py`
- Added support for CSS colors in Canvas2D.
- Added `css_color_to_rgba_cached`, using LRU cache to avoid re-calculating colorspace transformations.
- Added `GlobalCompositeOperation` to `canvas2d`'s `__init__.py`.
- Added support for multiple font families in `FontInfo`.
- Updated `skia` canvas2d implementation to use multiple font families and fallback to Roboto.

Common:

- Added `common.colormaps`, which provides colormaps and utilities for visualizing data.
- Changed instances of `ColorWheel` to use `colormaps.wheel` instead.
- Removed now unused `glimmer.color`.
- Modified `VecBase` to allow equality tests against tuple, e.g. `Vec2D(1,2) == (1,2)`.
- Added `create_missing` parameter to `image_diff` to make it easier to create reference images.

Vision:

- Significant rework of `glimmer.vision` to make it easier to work between camera space and machine space.
    - Added `CameraSpace`, which manages transforming between world space and image space.
    - Added tests for `CameraSpace`.
    - Reworked `circle_measurement.py` into `circles.py`.
    - Reworked `CircleMeasurement` and `annotate_circles()` into `WorldSpaceCircle` and `ImageSpaceCircle`.
    - Reworked `find_circles_with_known_diameter()` into `find_circles_with_known_diameter_mm()` and `find_circles_with_known_diameter_px()`.
    - Added tests for `find_circles_with_known_diameter_mm()`.
    - Reworked `ops.py` into `filters.py`.
    - Added tests for `blur_gaussian()` and `threshold_sauvola()`.
    - Renamed `ImageAnnotations` to `Annotator`.
    - Added `IHasAnnotate` interface for types that can be used by `Annotator` to draw stuff on images.
    - Added `Annotator.annotate()`, which takes an item or list of items and uses them to annotate the image.
    - Renamed `OpenCVBitmapImage` to `VisionImage` and also renamed `opencv_image_bitmap.py` to `image.py`.
- Added `Annotator._repr_png_` to make it easier to use in notebooks.
- Modified `annotate_circles` to annotate the camera's grid and crosshairs as well.
- Added `save()` and `encode()` helpers to `Annotator`.
- Added `Annotator.darken()` helper.
- Added `AnnotationStyles` for `Annotator`, making it easier to control how features are drawn. Additionally incorporated `colormap` support when drawing circles, making it easier to tell different circles apart.
- Updated `Annotator` to default to Roboto font.
- Loosened image diff tolerance for annotation tests, since the generated images can vary slightly across different platforms.
- Updated `fiducial-world-space-circles.webp` reference image since I changed the font to Roboto.
- Added `threshold_sauvola()` for local thresholding.
- Fixed a bug in `CircleMeasurement.from_image_space()` where it didn't save the ppmm.

Pick and Place:

- Added `VisualSeeker` along with tests, it's used to move the machine over a target using vision.
- Updated `PickAndPlace.calibrate_xy()` to use `VisualSeeker`.
- Initial version of `NozzleOffsetCalibration`, which can measure the real nozzle offset from the top camera using a mark-and-measure approach.
- Updated `pnp` to work with new vision stuff, integrated `CameraSpace` into `PickAndPlaceConfig`.
- Added `PickAndPlace.take_snapshot()` as a shortcut for `self.cameraio.take_snapshot()`.
- Added `staging_plate_z` and `workplane_z` to `PickAndPlaceConfig`.
- Renamed a few errors in `pnp.errors`.

CameraIO:

- Fixed type annotation in `cameraio_worker`'s `CameraIOViaFuraAdapter.take_snapshot()` method

Meta:

- Updated to Python 3.13.
- Switched from `opencv-python` to `opencv-python-contrib-headless` which gives us access to additional OpenCV functionality.
- Fixed some small type hinting issues with numpy arrays.
- Updated Ruff configuration for new version.
- Fixed up lint issues identified by new Ruff version.
- Updated host and tooling dependencies:
  | package | old | new |
  | ------------- | -------- | -------- |
  | pyright | v1.1.389 | v1.1.391 |
  | pytest-asyncio | 0.24.0 | 0.25.0 |
  | pytest | 8.3.3 | 8.3.4 |
  | ruff | 0.7.4 | 0.8.3 |
  | aiohttp | 3.11.7 | 3.11.10 |
  | numpy | 2.1.3 | 2.2.0 |
  | pydantic | 2.10.0 | 2.10.3 |

### December 6th, 2024

Inspired by the previous sprint's focus on simplicity and ensuring the Glimmer can be used as an application and from a scripting context (like leash), this sprint further simplified the codebase and brought large improvements to how things fit together. Highlights include:

- An all new `CameraIO` re-built from the ground up. It's now much simpler to construct and use, and it's now possible to use it from scripting contexts. The more composable implementation now makes it easier for us to support different strategies for streaming, controlling, and snapshotting cameras.
- The introduction of `glimmer.leash`, a module designed specifically to be used for scripting. The idea is to "absorb" [opulo-inc/leash](https://github.com/opulo-inc/leash) into Glimmer, not only unifying the codebases but providing a means to test and experiment with Glimmer's functionality. Presently most of the functionality is tucked away in nested variables (for example, `lumen.machineio.motion.set_light(...)`) but we'll add shortcuts in time. `glimmer.leash` has already proven to be extremely helpful in testing out vision algorithms.
- A re-write of the `settings` subsystem into a much simpler implementation and a switch from `json` to `toml` files. Toml is useful because it lets us have comments and whitespace in settings files, and Glimmer takes special care to preserve those when saving.

#### Host

Common:

- Added `is_linux()` and `is_macos()` helpers for `system_info`.
- Added `pydantic.model_diff()` helper.
- Fixed a bug in `model_replace()` when using nested models.
- Remove unused `aio.restartable`.
- Added additional aliases for `format_units`, such as `mm` for millimeters.
- Added `pytest_context.try_context()` helper.
- Updated `image_diff` with the ability for it to run via command-line using `python3 -m glimmer.common.testing.image_diff img1.jpg img2.jpg`, for testing.
- Support scalars in `Vec2D`/`Vec3D`'s `scale()`
- Implemented proper support for alpha and blend mode in `SkiaCanvasRenderingContext2D.draw_image()`.
- Made the `IImageBitmap` interface runtime checkable.
- Added `ImageTransforms` to `canvas2d`'s exports.

App:

- Added a simple way to disable various workers in `app.py` to aid with debugging.
- Combined `pnp_worker.py` into `machineio_worker.py`.
- Modified `machineio_worker`'s settings callback to not explode if connecting to the port fails.
- Updated workers to use the new `glimmer.settings` over the old settings subsystem, simplifying a bit of their startup logic.
- Updated `cameraio_worker` and `machineio_worker` to work with the new `PickAndPlace` <-> `CameraIO` connection.

Leash:

- Added initial, incomplete `glimmer.leash`.
- Updated leash to work to with `cameraio`, meaning that it's now possible to connect to the machine, start the cameras, and perform a x/y calibration via leash!

MachineIO:

- Added `pyserial_list_devices.py`, which handles listing relevant serial ports on Linux.
- Added a simple `main()` to `pyserial_list_devices.py` to help with testing it on real hardware.
- Fixed an issue where `pyserial_list_devices()` couldn't read any info because I forgot to return a string.
- Added `SerialGCodeIO.list_devices` as an alias to `pyserial_list_devices.list_devices`.
- Wired up `gcodeio.list_devices` RPC for Fura.
- Added `machineio.find_lumen_serial_port()` helper.
- Added `IMachineIO` interface and `LumenMachineIO` implementation, which gathers some of the common elements of `machineio_worker` and `leash` together.
- Moved `find_port` from `leash` into `LumenMachineIO`, allowing both the host and leash to automatically discover and connect to the lumen motherboard and simulator.
- Fixed small bug where `_find_serial_port()` didn't correctly print the auto-discovered port.
- Added `MotionControllerStub` to `machineio/__init__.py`.
- Modified the startup gcode to set a stepper idle timeout instead of an overall printer timeout, since the printer timeout totally kills the "printer" and makes it impossible to reconnect to the motherboard without physically resetting it.

CameraIO:

- Significantly reworked `cameraio`:
    - Replaced the `ICamera` interface and `BaseCamera` class with a new `Camera` class with a focus on simplicity. It's now possible to do all necessary camera operations with just a `Camera` instance, including starting and stopping camera streaming. Instead of relying on concrete subclasses of `Camera`, it now uses role-specific `CameraStreamer`, `CameraSnapshotter`, and `CameraController` interfaces that allow a great deal of flexibility while simplifying integration with our various options for camera streaming and control.
    - Reworked concrete functionality in the various old `BaseCamera` subclasses into role-specific `CameraStreamer`, `CameraSnapshotter`, and `CameraController` classes:
        - Reworked `UstreamerCamera` into `UstreamerStreamer` which solely handles streaming and `V4L2Controller` which handles camera controls.
        - Reworked `VirtualCamera` into `VirtualStreamer` to handle the streaming aspect and `StubController` to handle the pretend camera controls aspect.
        - Reworked `HttpCamera` into `HTTPSnapshotter`, which solely handles grabbing snapshots from `ustreamer`-compatible camera feeds.
        - Removed `NullCamera`, it's no longer needed.
    - Reworked `CameraManager` into `ManagedCamera`, whose role is to provide a long-lived wrapper over the emphermal `Camera` instances. This allows us to change camera configuration and have Glimmer re-construct the camera without needing to teardown and restart the whole program.
    - Reworked some type names and roles:
        - Renamed `CameraDriverConfig` to just `CameraConfig`.
        - Renamed `CameraConfig.driver` to just `type`.
        - Renamed the ambiguous `http` type to `external`.
        - `CameraState` now includes `CameraConfig` instead of the ambiguous `device` field.
        - Removed `CameraManagerState`.
    - Reworked `CameraIO` around the new `ManagedCamera` interface, simplifying it significantly.
    - Updated `camera_worker.py` to use the updated `CameraIO` interface.
    - Removed usage of `asyncio` throughout, making all I/O synchronous and simplifying the mental model of execution.
    - Added tests for `camera.py`, `managed_camera.py`, `virtual_streamer.py`, and `types.py`.
    - Moved errors from `cameraio/types.py` to `cameraio/errors.py`.
- Modified `cameraio` to avoid changing settings concurrently.
- Renamed `make_example_controls()` to `create_example_controls()`.
- Fixed `create_ustreamer_and_v4l2_camera()` to use `V4L2Controller` instead of `StubController`
- Fixed up validation errors in camera settings caused by pydantic being grumpy about toml containers.
- Tweaked logging in `cameraio` a little bit.
- Added limited `ICameraIO` interface and `CameraIOStub`.
- Updated `cameraio`'s `take_snapshot()` to return an `ImageBitmap` instead of unnecessarily re-encoding it to bytes.
- Fixed camera tests to accommodate `take_snapshot()` returning an image instead of encoded bytes.

Pick and Place:

- Updated `pnp` to use `cameraio`'s `ICameraIO` interface instead of its own.

Vision:

- Modified `detect_circles` to use gaussian blur and updated the default values, this leads to better results with circle detection.
- Added `ImageAnnotations.annotate_camera()` helper.
- Renamed `fiducial_detection` to `circle_measurement` and renamed `detect_fiducials` to `find_circles_with_known_diameter`.

Simulator:

- Added `simulator.dotrun`, which allows the host to automatically connect to the simulator if it's running.

Settings:

- Added `glimmer.settings` to replace `glimmer.subsystem.settings` with a much simpler implementation.
- Removed the old, now unused `glimmer.subsystems.settings`.
- Switched settings from json to toml, allowing us to have comments and such in `settings.toml`.
- Removed unused `replace` argument to `Settings.update_section()`

Updated dependencies:

- Updated `loglady` dependency to `2024.11.29`

Misc:

- Added debug snapshot images to host's `.gitignore`.

#### Client

- Wired up camera image transforms on the client, including CSS matrix transforms on the camera preview.
- Updated client-side `cameraio` with new changes from host, added new `camera-transforms` element to controlling camera rotation/mirror.
- Patched up client-side to work with new changes to `cameraio`.

### November 25th, 2024

A long sprint means a long changelog, but goodness I didn't expect it to be quite this long. Highlights include:

- A _huge_ revisit of "Subsystems" and reworking them into "Workers", removing direct dependencies on Fura and leading to a great deal of simplification. This makes Glimmer's bits far easier to use in other programs (like `leash`) and makes things easier to test and maintain. It should now be much easier to trace Glimmer's inner workings starting from `glimmer/app/app.py`.
- A small shift in how we treat `GCodeIO` created a domino effect of simplifying every system that depends on it directly or indirectly. `GCodeIO` is now a long-lived instance instead of a transient object that's replaced every time the host connects to the controller, and this change in perspective allowed me to rip out entire stacks of code.
- Improvements to `Canvas2D` spurned by supporting image transformation in `cameraio`. It's now much easier to work with `ImageBitmap`s - you can now freely use `SkiaImageBitmap` and `OpenCVImageBitmap` interchangably!
- An absurd amount of code gardening, improving various aspects of the host codebase. It's a nicer place to be now.

#### Host

Common:

- Removed `glimmer.common.result`, it was more trouble than it was worth.
- Removed `IntrospectGenericBases`, all code that used this was refactored to use simpler `__init_subclass__` hooks.
- Added `Emitter.pair()` helper constructor, which returns an `Emitter` and an `Event`.
- Added `SimpleObservableState` helper, useful for managing a `state` variable and having `on_state_changed()` events.
- Added `pydantic.model_replace()` helper.
- Added `pydantic.model_validate_default()` helper.
- Added `ExceptionAsStr` pydantic helper.
- Fixed crash when `system_info` couldn't find the release version.

Common/AIO:

- Removed `call_periodically()` in favor of having the calling code invoke `create_task()`, updated `periodic()`'s type hints to use `AsyncFunction`.
- Added `aio.types` with some useful type aliases.
- Improved types for `RunnerThread.run_in_loop()` and `RunnerThread.run_in_loop_future()`.
- Changed generic `Callable` argument to `CoroutineFunction` for `Restartable`.
- Changed `aio.RunnerThread` to not needlessly delete the reference to the loop on shutdown.

Common/Threading:

- Added `Promise` class methods `from_value()`, `from_error()`, and `from_callable()` to help with creating promises synchronously.
- Updated `SequentialDispatcher` to not use old `Promise.from_callable()`.
- Removed unused `DeferredObjectProxy`.

Common/Math:

- Added `math.Matrix3` for 2d transformations.
- Added `BBox.constrain_scalar()`.
- Added `Vec2D.is_close()` / `Vec3D.is_close()` helpers for comparison, especially in tests.
- Removed usage of `IntrospectBaseClasses` in the `Vec`/`BBox` classes in favor of simpler `__init_subclass__` hooks.

Common/Web:

- Reworked how `websocket.Connection.handle` manages its reading and writing tasks, fixing an issue where shutting down the host would result in a benign but annoying `InvalidStateError`.
- Added `is_closed()` and `setup_app()` to `websocket.ConnectionManager`, renamed `close_all()` to `close()`.
- Fixed `web/runner_test.py` to use `CancelledError` instead of private `web.GracefulExit` error.

Common/JSON-RPC:

- Removed unused `jsonrpc.group`.
- Added `jsonrpc.Router.method_schemas()` helper.
- Added `WSJSONRPCPlugin` which handles gluing `aiohttp` and `jsonrpc` together.

Common/Fura:

- Reworked some Fura terminology around "Host"/"Service" - "ServiceHost" becomes "Worker", likewise things named with "Host" or "Service" have been renamed to use "Worker".
- Improved `fura.asyncio` - it now behaves more like its threaded sibling, where the event loop runs "forever". Additionally renamed `call_soon()` to `run_soon()` to be consistent with asyncio terminology.
- Added `call_soon()` to Fura's `IWorker` and `IWorkerContext` interfaces, added tests for it in `thread_worker` and `async_worker`.
- Removed Fura's `async_start()` and `async_stop()` callbacks
- Removed `fura.global_context` as it wasn't used.
- Removed special case in `AsyncWorker.call_soon()` where a closed loop would return a cancelled promise. This causes the coroutine to never get awaited and doesn't give the loop a chance to raise a RuntimeError.

Common/Canvas2D:

- Added `canvas2d.helpers.transform_image()`.
- Simplied `IBitmapImage` interface with straightforward `load()`, `save()`, and `encode()` methods.
- Added new `IHasImageData` interface to simplify dealing with different types of image sources, such as instances of `ImageBitmap`, `Canvas2D`, and other implementations (such as OpenCV).
- Renamed `_internals.py` to `internals.py`, making it public so alternative implementations (such as OpenCV) can use the pieces in there.
- Implemented `set_transform()` and `transform()` for `SkiaCanvasRenderingContext2D`
- Reorganized Canvas2D so that consumers don't need to import `Skia*` types at all.
- Added tests for `internals`, `SkiaBitmapImage`, and `SkiaCanvas`.
- Added basic test for `SkiaCanvasRenderingContext2D`.

Common/Testing:

- Added `testing.pytest_context`, a foundational pytest plugin that provides access to the test function's context (module, class, etc.)
- Added `testing.resources`, a pytest plugin that provides access to file resources that live alongside tests.
- Added `testing.image_diff`, a pytest plugin that provides image comparison and similarity assertions.

RPC:

- Reworked `rpc` subsystem into simpler `rpc_worker` and `fura_bridge`. RPC is now set up in `app/rpc_worker.py`.
- Lifted `glimmer/subsystems/rpc` up to `glimmer/rpc`.
- Modified `fura_bridge` so that it logs available RPCs in alphabetical order.

MachineIO:

- Split `GCodeIOSession` in two and changed their behavior: `SerialGCodeIOConnection` now does most of what the old class does, and `SerialGCodeIO` now handles connection and re-connection logic.`SerialGCodeIO` removes the need for `MachineIO` to complete re-create the `GCodeIO` instance for every connection, making downstream users much simpler as they no longer have to worry about the `GCodeIO` instance changing underneath them.
- Reworked state management for `GCodeIO` - added `GCodeIOState`, removed `is_connected()` and `port_name()` getters, and moved `connect_to_port()` into `SerialGCodeIO`.
- Removed the `MachineIO` class and `MachineIOState`. Because `SerialGCodeIO` now handles re-connection logic it's no longer needed.
- Added `app/machineio_worker.py`, which handles instantiating all machine I/O related classes and wiring them up to Fura. `machineio` itself has no dependency on Fura.
- Lifted `machineio` out of `glimmer/subsystems` and into `glimmer/` and flattened the directory structure under `glimmer/machineio`.

MachineIO/Motion:

- Reworked `motion/subsystem.py` and eliminated it and `MachineIOSubsystem` as the new behavior of `SerialGCodeIO` removes the need for it. Motion is now initialized and wired up in `app/machineio_worker.py`.
- Moved everything under `subsystems/motion` subsystem into `machineio/`, combining the motion and machineio packages.
- Added `LumenMotionControllerConfig` and moved axis limit handling into `LumenMotionController`.
- Reworked on `MotionController` handles connection and disconnection. It now listens directly for `gcodeio`'s `on_connected()`/`on_disconnected()` events and provides a `MotionControllerState.connected` property to make it easier for users of `MotionController` to check if the connection is valid without having to use `gcodeio` directly.
- Removed `MotionController.connect()` and folded its behavior into `MotionController.reset()` and added a note on why the firmware info is read when connecting.
- Added `MotionControllerStub` for testing.
- Added `motion_controller_helpers` with `StateHelper` and `VirtualAxis` helpers and updated `LumenMotionController` to use those helpers, simplifying it a bit.
- Updated `LumenMotionController` to use `SimpleObservableState`.
- Updated `IMotionController` to use `Protocol` over `abc.ABC`.

PhotonIO:

- Reworked `photo/subsystem.py` and eliminated it along with `_PhotonSubsystem` as the new behavior of `SerialGCodeIO` removes the need for it. Photon is now constructed and wired up in `app/machineio_worker.py`.
- Renamed `photon` to `photonio`, moved files in `photonio/protocol` up to `photonio/`, and lifted `glimmer/subsystems/photonio` to `glimmer/photonio`.
- Moved `struct` from `common` into `photon` since that's the only place that uses it, and cleaned up the way format specifiers are passed in.
- Updated `Photon` to use `SimpleObservableState`
- Renamed `Photon`'s `io` argument to `rs485io` to disambiguate.

CameraIO:

- Reworked `cameraio` based on the new Fura patterns to separate it from Fura implementation details. CameraIO RPCs now get wired up in `app/cameraio_worker.py`.
- Added `CameraImageTransforms`, replacing the previously hacky implementation exclusive to `UstreamerCamera`. This makes it where all cameras can apply transforms during `get_snapshot()` and makes it possible to share transforms with the client so that CSS transforms can be used on the stream preview.
- Reworked `cameraio` to drop usage of `Result` type.
- Reworked exceptions in `cameraio` to use named exceptions with pre-set message strings.
- Changed `CameraIO.apply_settings()` to raise validation errors if validation fails and default values aren't explicitly wanted.
- Lifted files in `cameraio/_cameras/*` to just `cameraio/`
- Lifted `glimmer/subsystems/cameraio` to `glimmer/cameraio`, moved `cameraio/_cameras/*` to `cameraio/`, and renamed `cameraio/_v4l2` to `cameraio/v4l2`.
- Moved `glimmer.common.mjpeg` to `glimmer.cameraio.mjpeg`, since `cameraio` is the only thing that uses it.

Pick and Place:

- Reworked `IPickAndPlaceIO` so that `PickAndPlace` now uses `machineio.IMotionController` directly. `PickAndPlace` also accepts a `ICameraIO` instance, though that interface is unfinished.
- Reworked `PickAndPlace` to utilize `IMotionController` functionality. It now listens for state changes on `MotionController` and derives some of its state directly from the motion controller state, reducing the need for us to manually duplicate and track state already covered by the motion controller.
- Removed axis constraint handling from `PickAndPlace`, since `MotionController` now handles that.
- Added `pnp.types.NozzleConfig` for `PickAndPlaceConfig.nozzles` instead of having `PickAndPlaceConfig.nozzle_offsets`.
- Moved state checking from `PickAndPlaceState` to `PickAndPlace._check()`, keeping the state class simple.
- Updated `PickAndPlace` to use `SimpleObservableState`.
- Removed usage of `Result` throughout `pnp`, added named `Error` classes in `errors.py`.
- Added basic tests for `PickAndPlace` using `MotionControllerStub` and `CameraIOStub`.
- Reworked `PickAndPlaceService` into `glimmer/app/pnp_worker.py` and made it so the `pnp` and `machineio` run within the same worker.
- Lifted `glimmer/subsystems/pnp` up to `glimmer/pnp`.

Vision:

- Lifted `glimmer/subsystems/vision` up to `glimmer/vision`.
- Reworked `VisionImage` into `OpenCVImageBitmap` to match the new `canvas2d.IImageBitmap` interface and added tests.
- Added very basic test for `fiducial_detection`.

Settings:

- Loosened return type for `UseSectionListener`, it didn't need to strictly be "None".
- Modified settings so that it doesn't trigger a save unless the settings have actually changed.

Simulator:

- Implemented `M400` (finish moves) in the Lumen simulator.
- Updated `simulator` to use new `ImageBitmap` and `Canvas2D` interface.

Updated dependencies:

- `aiohttp` to 3.11.7.
- `numpy` from 2.1.2 to 2.1.3
- `pydantic` from 2.9.0 to 2.10.0
- `python-ulid` from 2.7.0 to 3.0.0
- `rich` from 13.8.0 to 13.9.4
- `skia-python` from 130b10 to 132.0b11
- `v4l2py` 3.0.0 to `linuxpy` 0.20.0
- `ruff`
- `pytest`

#### Client

- Updated client stores to match host-side changes to machineio services.
- Updated elements for changes to stores following host-side changes.
- Fixed a few instances where `machineio` was used for RPC methods/events instead of `gcodeio`.
- Removed now unnecessary use of `gcodeioStore.connected` in `motionStore`.
- Fixed bug in `camera-settings.ts` that prevented all of the form data from being submitted.

### November 8th, 2024

This sprint focused on cleaning up some tech tech in the frontend, and netted us better form handling, better input elements, a reduction in redundant code, and more tests. `<gl-field>` is now our general-purpose wrapper for any input element and takes care of layout, styling, labels, and displaying validation errors. An expanded `getFormData()` allows us to more easily pluck data from forms in a format ready to sent to the host.

Other fun bits include the beginnings of the wiring up the `pnp` subsystem to the client. There's still a lot to do, but it's exciting to be able to push a button on the client and watch the machine move and perform vision!

#### Host

- Moved nozzle state from `PickAndPlaceState.nozzle_*` properties to separate `NozzleState` class, made `PickAndPlace` calculate nozzle and head locations automatically during `notify_state_changed`. (38ad4b4)
- Wired up state change events for the `pnp` subsystem. (62ac034)
- Removed usage of `Decimal` throughout the codebase, replacing it with `float`. We don't need the additional precision & stability that `Decimal` brings, Python and TypeScript's double-precision `float`/`Number` are sufficient. (beb0bcad, f3b536c6)
- Renamed the virtual `z1`, `z2` axes to `z_left`, `z_right` and added virtual `r_left` and `r_right` axes to make nozzle-related axes have a common, consistent naming scheme. (c418092)
- Changed settings to save `settings.json` with indentation and whitespace so it's easier to read/modify as a human. (020c32c)
- Modified the simulator visualizer's starting ports to avoid collision with the host's default vision stream port. (641b5f6)

#### Client

Pick & place debugging:

- Added barebones `pnp` store and debug workbench, currently just dumps the pick and place state. (37cd43b)
- Added `pnp` RPC methods to `pnpStore`. (18af09b)
- Added `NozzleState` to `pnpStore` and `<gl-pnp-debug>`. (535dc9e)

Improvements to machine & camera controls:

- Simplified some of the aspects of `machine-control-axes`. (e8cc89b)
- Added `machine-control-virtual-axes` element to display the state of and control virtual axes. (3da4c7c)
- Tweaked `camera-controls` to reduce code repetition a little bit. (87518ea)
- Modified `camera-controls` to bind values to `<gl-combobox>` as a string. (f40070d)

Introducing `<gl-field>`, improvements to input elements, and removal of redundant code:

- Added initial implementation of `<gl-field>` container for form fields. (f88a37e)
- Added basic tests for `<gl-field>`. (e3c686e)
- Added `<gl-field horizontal>` to layout fields horizontally. (5790eaf)
- Modified `<gl-field>` to completely elide the label and label-addon parts when they're empty. (eacfc02)
- Modified `<gl-field>` to set `ariaLabel` on the primary control element. (f90e8e4)
- Made small adjustments to `<gl-field>` styling. (266d180, ccf89cd)
- Replaced `field-group` with `field` in `elements/index.ts`. (323e43d)
- Removed `<gl-field-group>`, as `<gl-field>` has all of its functionality. (8b4d17e, 5132d93)
- Removed `form.gallery.ts`, `field.gallery.ts` serves the same role. (993e63b)
- Renamed `<gl-text-field>` to `<gl-text-input>` (fadba98)
- Updated all instances of `<gl-text-field>` to use `<gl-text-input>` as well as wrapped all form controls in `<gl-field>`. (7420a1b)
- Removed `label`, `requiredIndicator`, and error message display from `<gl-text-field>`. (b7739de)
- Removed `label`, `requiredIndicator` and such from `<gl-switch>`. (4b6b14a)
- Removed `label`, error display, and stuff from `<gl-combobox>`. (ae104fc)
- Removed `label` and such from `<gl-range>`. (963bd04)
- Renamed `<gl-range>` to `<gl-slider>`. (a2e8872)
- Added `role` to `combobox`. (bda0e52)
- Fixed `<gl-combobox>` having the wrong role. (3ad5498)
- Removed now unused custom `--invalid` event. (2aa9e75)
- Removed unused `text-field/helpers.ts` (2ac918f)
- Fixed a bug in `<gl-combobox>` where options that are generated wouldn't properly work with `.value`. (c790652)
- Added support for `readonly` property on `<gl-switch>` (f1300d1)
- Made small improvements to `<gl-switch>`, including adding support for an "on" icon. (aca9b0c)
- Tweaked disabled input background for better contrast. (24ab5f7)

Improved form helpers:

- Moved `getFormData()` to `glimmer/lit/forms` and expanded its functionality and added tests. (62d5c44)
- Added `collectValidationMessages` and `predicates` to `@glimmer/lit/forms` (2c5fbc1)
- Updated all uses of old `getFormData()` to use the new one in `@glimmer/lit/form`. (cc2c3e2)
- Made `getFormData`'s types more specific (5094e82)
- Modified `text-field` to be compatible with `getFormData()` and added tests for that. (46ffb23)
- Updated `switch` to be compatible with `getFormData()` and added basic tests. (f176850)
- Updated `range` to be compatible with `getFormData()` and added basic tests. (68202f9)
- Added basic test for `<gl-combobox>`'s compatibility with `getFormData`. (b7ce7b3)
- Modified instances where we bind to a form control `value` to use the `live()` directive (37ad5db)
- Added simple tests for `element-internals`. (2e5073c)

Improvements to design tokens & css:

- Removed `--gl-` prefix from design tokens. (b10482d)
- Added base `--size-{n}` design tokens. (6602f64)
- Added gallery for `size` tokens and updated gallery for `spacing` tokens. (a82e7a3)
- Updated typography tokens to use new `--size` tokens. (d321625)
- Replaced more instances of raw sizes with base size design tokens. (e93846a)
- Added `designTokenStyles` directly to `<gl-gallery>` so that design tokens can be properly looked up by gallery entries using just `host`. (f08dc88)
- Added `--size-container-{n}` design tokens and replaced usage of raw `px` values. (4d4805b)
- Added `stylelint-value-no-unknown-custom-properties` plugin to keep us from using non-defined css variables. (1bd011c, 0021269)
- Fixed small styelint issues (8227410, d1387c2)

Other stuff:

- Added overload to `object.unflatten` that can preserve the type for the values. (893ce41, 26e305f, 4c9e147)
- Limited maximum recursion for `<gl-debug-show-object>`. (f6716c1)
- Removed usage of `IsAnchorLike` in `<gl-sidenav-item>`, it wasn't really needed. (9ae7077)
- Removed `lit/anchor.ts`, it's unused (c75b59f)
- Removed usage of `@watch` and `IsWatchable` from `<gl-icon>` (8f83ff5)
- Removed `lit/watch.ts`, it's now unused. (b92fb74)
- Fixed popover having a white background, visible when opening the combobox menu. (82179c7)
- Fixed combobox menu colors. (acd9b9a)
- Fixed direction of animation for `<gl-dialog>`'s left & right variants. (b132d06)
- Fixed a few instances where the client assumed a `Decimal` type from the host. (afee0421)
- Updated client dependencies, mostly just tooling-related. (0f4466c)

#### Unsorted

### October 29th, 2024

This sprint focused on getting the vision prototype to the point where it could be used by the pick and place code to calibrate the machine's x/y axes, which it did successfully!

Highlights include a vastly simplified `pnp` subsystem, `motion` taking on virtual axes, some debugging quality of life improvements, and the removal of shoelace as a dependency.

At this point vision doesn't really exist as a separate subsystem, the `pnp` subsystem doesn't invoke vision actions via Fura, it just calls the functions in a blocking manner. This is fine for now and probably doesn't need to change any time soon, but as we look towards the future we should be careful not to couple these too tightly as we will likely need to put Fura between them eventually.

I'm also reflecting on the use of the `Result` type in practice, as I'm not sure how much I like it now that it's being used extensively in the `pnp` subsystem. I _really_ like explicit errors, but I'm not sure if the "noise" is worth it.

#### Host

PNP:

- Re-worked `pnp` subsystem, simplifying and flattening the code.
- Implemented a basic version of `calibrate_xy()`.
- Flattened `Vec2D/Vec3D` parameters for `PickAndPlaceService` into primitive coordinates, simplifying the interface boundary.
- Started the process of pushing the virtual Z1/Z2 axes into `motion` subsystem. `pnp` now expects each nozzle to have an independent axis.
- Updated `pnp` subsystem to use new virtual axes in `motion`.
- Moved shared types from `_pnp.py` to `_types.py`.
- Switched `pnp` from using integer indexes for nozzles to using strings (`left`/`right`) like `motion` does.

Motion:

- Modified `motion`'s logging so it doesn't spit out a super long string with the firmware info.
- Modified `MotionSubsystem` to call `controller.reset()` upon successful connection.
- Added `AbstractMotionController.set_movement_speed()` and implemented it for `LumenController`.
- Implemented `M204` gcode command (set acceleration) for the simulator and updated tests.
- Fixed default light colors not working because their alpha component was `0`.
- Pushed virtual z axes and safe z into the `motion` subsystem.
- Added `AbstractMotionController.safe_z()` method.
- Implemented virtual `z1` and `z2` axes in `LumenController`.

Vision:

- Added `VisionDraw.draw_crosshairs()` and `draw_grid()`.
- Updated `VisionDraw` to use "difference" blending for the crosshair and grid to make it easier to see.
- Renamed `VisionDraw` to `VisionAnnotate`.
- Moved `detect_circles()` into `VisionOps`.
- Modified `VisionOps.detect_circles()` to always return a list and limit the max number of results.
- Changed `VisionAnnotate.__init__()` so that it can be created using basically any other class in the `vision_image` module.
- Added `VisionAnnotate.annotate_circle()`, `annotate_circles()`, and `draw_label()`.
- Prototyped `detect_fiducials()` and `annotate_fiducials()` in the vision notebook.
- Moved fiducial measurement prototype to `fiducial_measurement` module, added `FiducialMeasurement` class to simplify working with measurement results.
- Created `test_against_corpus.py` script for testing fiducial detection against reference images.
- Started on moving vision prototype code into `glimmer.subsystems.vision`.
- Added `VisionImage.from_jpeg_bytes()`.

CameraIO:

- Added `flip_horizontal`, `flip_vertical`, and `rotation` fields to `CameraSettings`.
- Changed `UstreamerCamera.snapshot()` to apply rotation and flip settings.
- Added note about rotation/orientation being hacky in `UstreamerCamera.snapshot()`.
- Added `cameraio.snapshot()` method to `cameraio`'s Fura service.

Canvas2D:

- Added `global_alpha` and `global_composite_operation` support to `SkiaCanvasContext2D`
- Changed `SkiaCanvas2DContext.draw_text()` to use Skia's experimental text layout interface, allowing it to properly draw unicode characters.
- Updated dependency on `skia-python` for the host.
- Added support for creating a `canvas2d.SkiaImageBitmap` from any `canvas2d.ImageBitmap`.
- Added support for passing a `PathLike` to `canvas2d.ImageBitmap.save()`

Common & other:

- Added `numpy` and `opencv-python` to host dependencies
- Bumped `pyright` version to `v1.1.385`
- Changed `websocket.Connection()` to not log every message unless asked.
- Added ability to spawn a repl in the glimmer host to help with development and debugging
- Moved runtime dependencies from `tool.hatch.envs.default` to `project`.

#### Client

Removed remaining usage of Shoelace and dropped the dependency:

- Removed usage of `<gl-color-picker>`.
- Removed remaining Shoelace-related code.
- Removed `@shoelace-style/shoelace` from `package.json`.

Updated camera controls:

- Added camera flip and rotation settings to client.
- Fixed `change`/`input` event behavior in `<gl-range>`, which was incorrectly emitting `change` events during dragging.
- Added linked number fields to range fields in `camera-controls`, making it easier to set controls to specific values.
- Fixed missing padding on camera controls.

Improved debugging:

- Changed `connectionStore` to set `window.glimmerRpc` to make it easier to interact with RPC services via browser devtools.
- Added `connectionDebugStore` and re-implemented `<gl-debug-rpc>` to use it, fixing a long-standing issue where the RPC debug screen couldn't track RPCs that happened while not looking at the screen.
- Changed `jsonrpc.Connection` to fire _either_ `onResponseRecv` or `onNotification`, never both.
- Added `BoundedDeque.clear()`.
- Modified how `machine-connection` shows firmware details to make it more concise.

### October 11th, 2024

Highlights from this sprint include finishing up the camera control user interface, lots of improvements to Canvas2D, and the start of prototyping the vision subsystem.

#### Host

Vision experiments:

- Created `experimental/notebooks/vision.ipynb`, a notebook for prototyping some of the vision functionality.
- Prototyped various aspects of vision, including `VisionImage` to wrap OpenCV image data, `VisionOps` to make it easier to apply OpenCV operations, and `VisionDraw` for visualizing features.

Canvas2D:

- Moved `canvas2d` into `glimmer.common` and created proper interface types for it.
- Added `canvas2d.ImageBitmap` and implemented `draw_image()` functionality.
- Updated `canvas2d.Color` to allow an `(r, g, b)` tuple in addition to an `(r, g, b, a)` tuple.
- Added extended support for converting `ndarray`s (like those from OpenCV) to `SkiaImageBitmap`s.

CameraIO:

- Fixed cameraio's `save_settings()` so that it properly saves the vision stream's settings.
- Added `_linuxpy_stub` to allow imports to work on non-Linux hosts.

Common & other:

- Added the `experimental/` directory.
- Moved vignettes under the `experimental/` directory.
- Updated Python build instructions for Python 3.12.6.
- Fixed tests for `web_runner`, as they didn't account for the new behavior where exceptions are no longer swallowed.
- Fixed `aio.runner_thread` so it doesn't unnecessarily repeat exceptions during shutdown.
- Fixed use of `turtle.Vec2D` instead of our `Vec2D` in `vec3d_test.py`.
- Upgraded pyright to `v1.1.384`.

#### Client

- Finished wiring up basic camera control and settings UI in `GlSettingsWorkbenchCameras`.
- Added new elements `<gl-tab-group>`, `<gl-tab-list>`, `<gl-tab>`, `<gl-tab-panels>`, and `<gl-tab-panel>`, altogether encompassing basic functionality for tabbed views. This allows some of our elements to use markup instead of a `RouteController` to swap between views.
- Added `<gl-tabnav>` and `<gl-tabnav-item>` which provide a visual tab navigation for `<gl-tab-group>` and friends.
- Improvements to `selectable`'s mixins, allowing `SelectionControllerOptions` and `KeyboardNavigationOptions` to be customized on mixed-in classes.
- Improvements to `keyboard-navigation`, including preventing duplicate events, reducing attribute changes, adding new events for when navigation is enabled and disabled, and "automatic" activation behavior.
- Upgraded client dependencies.
- Fixed up some minor lint issues.
- Removed test groups for now, since it caused some tests to be run multiple times and there isn't an easy way to solve it.

### September 27th, 2024

This sprint focused on finishing up `cameraio` and starting on the UI for configuring cameras. This includes a high-level `v4l2` wrapper along with a `ustreamer`-backed camera implementation. Other interesting bits include a full `ustreamer` _simulator_ and improvements to foundational `asyncio` code.

#### Host

CameraIO:

- Implemented new RPC commands `cameraio.apply_settings()`, `cameraio.write_controls()`, and `cameraio.list_devices()`.
- Implemented `UstreamerCamera`, which uses `ustreamer` to provide camera streams to the application.
- Implemented _camera controls_ throughout `CameraManager` and concrete `ICamera` classes, with `UstreamerCamera` using `v4l2`.
- Implemented settings saving and loading, which saves and loads both device settings and camera controls.
- Added `v4l2` wrapper library for handling listing camera devices and reading & writing camera controls for V4L2 devices, with its interface consisting of `list_devices()`, `get_device_info()`, `list_device_controls()`, `read_device_controls()`, and `write_device_controls()` and providing the `DeviceInfo`, `Controls`, and `ControlValues` types.
- Reworked parts of `CameraManager` and `CameraSettings` to simplify implementation along with adding basic tests for `CameraManager`.
- Reworked the `ICamera` interface and concrete classes around a single `run()` command instead of separate `start()/stop()`.
- Reworked `CameraIOSubsystem` to simplify how it manages tasks.
- Added `BaseCamera` to simplify implementation of `ICamera` classes.

MJPEG:

- Moved `mjpeg` from `glimmer.common.web` to a new package in `glimmer.common.mjpeg`.
- Fully implemented `python3 -m glimmer.common.mjpeg` as a `ustreamer` simulator, allowing us to use `mjpeg` as a virtual camera for production and testing.

Common & other:

- Added `glimmer.common.events` to replace `blinker` dependency
- Added `aio.Restartable` to help simplify the implementation of long-running, restartable tasks.
- Improvements to `aio.Process`'s logging, making it easier to debug.
- Improvements to `aio.RunnerThread` to make sure its main task is properly done before existing.
- Added `aio.tasks.shield_until_complete()`, `aio.tasks.cancel_and_wait()`, `aio.tasks.sleep_forever` helpers.
- Improvements to `WebAppRunner` to properly handle cancellation and running on the main thread.
- Fixed bug in `Canvas2D.as_jpeg()` where the underlying data buffer would be freed before a copy could be made by the calling code.
- Fixed up `system_info` to work on linux machines that aren't a Raspberry Pi.

Tooling:

- Remove pylance's `reportUnusedCallResult`, since it is too prone to false positives.
- Add log files to gitignore
- Fix vscode's test discovery for the host

#### Client

Began implementing the UI for configuring and controlling cameras:

- Added `cameraioStore`.
- Added `<...camera-status>`, `<...camera-settings>`, and `<...camera-preview>` elements.

Other changes:

- Added `throttle()` helper.
- Added `Array.unique` helper.
- Added `fixupHostname()` helper.
- Add `nobuttons` for `<gl-dynamic-tabs>`
- Allow icons, `<strong>`, and `<code>` inside of `<gl-menu-item>`
- Add `<gl-menu horizontal>`
- Fixed up `Connection` to correctly connect to host running on separate machine.
- Fixed up `bundle.ts` to create the `dist/` directory if needed.

### September 12th, 2024

This sprint focused on bringing the `cameraio` subsystem to life. While not finished, the groundwork has been laid and we're setup well to finish it up during the next sprint. `cameraio` is responsible for managing communication with the cameras _and_ managing the "virtual" camera that shows images generated by the host - such as when debugging vision scripts.

So far, the basics of `cameraio`'s structure and operation has been built, including loading settings, error handling, state communication, and a full implementation for the host's virtual camera. Still to be done is `ustreamer` support, `v4l2` camera controls, `cameraio` RPC commands, and basic UI for configuring cameras and modifying controls.

#### Host

CameraIO:

- Created `glimmer.common.web.mjpeg_stream`, a module that manages MJPEG streaming of host-generated images based on work from the `vision` vignette. It also mimics `ustreamer`'s HTTP API, making it possible for the client to treat it exactly the same as a `ustreamer` source and making it a suitable stub for `ustreamer` in tests. Also fixed a fun bug where `mjpeg_stream` would send exponentially more frames due to re-using the `aiohttp` writer, which has been present since our earliest prototypes! :D
- Created basic `cameraio` subsystem along with the `ICamera` interface.
- Created the `InternalFeed` implementation of `ICamera` which wraps `mjpeg_stream` to allow the host to send generated images to the to the client.
- Added a small bit of code that uses `InternalFeed` to create an image with the current timestamp every second to test out the `cameraio` subsystem.
- Created the `HTTPCamera` implementation of `ICamera` which uses `aiohttp` to talk to any `ustreamer`-like camera. This will serve as the basis for the eventual `UStreamerCamera` implementation.
- Created `CameraManager` and `CameraSettings`, which is responsible for creating `ICamera` implementations based on settings, and can handle re-creating cameras when settings change.
- Started on `CameraControlsSettings`, which will eventually be used to expose and persist camera controls (contrast, brightness, exposure, etc).

Canvas2D:

- Created `glimmer.simulator.canvas2d` (soon to move to `glimmer.common.canvas2d`), a basic (and incomplete) implementation of the Canvas 2D Web API in Python. This makes it easier to "draw" images on the host side, and will eventually be available to vision scripts to help draw debug information during image processing. I chose to implement the browser API so that adapting any code that uses this should be easier.
- Added dependency on `Skia` to implement `canvas2d`'s functionality.

Simulator:

- Split the overly large `simulator.py` into separate `lumen_simulator.py` and `photon_simulator.py` files.
- Created a rough implementation of a "visualizer" for the simulator. This uses `canvas2d` to draw a representation of the simulator's state from the point of view of the top and bottom cameras. It then uses `mjpeg_stream` to expose those viewports as a continuous video stream. This essentially allows the simulator to simulate the cameras in addition to simulating the motherboard.

Common & other:

- Added `settings.async_use_settings` which is an async version of the `use_settings` helper that works with async Fura services.
- Lowered the default shutdown timeout for `glimmer.common.web.WebAppRunner` from `60s` to `0.5s`. This was set during initial prototyping to debug shutdown issues, but it's no longer necessary for it to be that high and causes `mjpeg_stream` to take a while to shut down if any clients are connected.
- Changed how `glimmer.common.aio.RunnerThread` releases references to be more consistent with other parts of the codebase.
- Added a check to see if `fura.AsyncIOServiceHost`'s thread is still alive before scheduling coroutines during `call_soon()`, fixing an issue where coroutines would be scheduled on a closed loop during shutdown.
- Trace unhandled promise rejections in Fura's `run_event_handlers_with_executor()` for the `Promise.all()` instead of just the individual promises.
- Added `promise.enable_raise_on_callback_errors()` to help debug issues where promise callbacks raised errors that were silently ignored.
- Fixed a bug where `Promise.all()` would silently fail when the last promise was rejected or cancelled.
- Added a special case to handle calling `Promise.trace_unhandled_exception()` on a Promise that was already rejected.

Tooling:

- Updated and **pinned** host dependencies.
- Explicitly set `asyncio_default_fixture_loop_scope` in `pyproject.toml` for `pytest-asyncio`.
- Made a few small tweaks so that tests work with `loglady`'s new pytest plugin.

#### Client

- Updated client dependencies, including upgrading to TypeScript 5.6.
- Fixed some small lint issues found by newer TypeScript, ESLint, and Prettier.

### August 15th, 2024

This sprint brings us an initial look at the high-level pick and place functionality. The new `pnp` subsystem composes the services exposed via Fura to provide **high-level** actions needed to execute the pick and place workflow- actions like "measure", "pick" and "place" now have a definition and an (incomplete) implementation. This is exciting, as it's now possible to see the machine do things like _calibrated_ movement, moving the camera and nozzle over the same spot, and even picking something at a specific location.

New in this sprint is the introduction of the `Result` types `Ok` and `Err`, inspired by [Railway Oriented Programming]. The key thing I wanted to solve with this is to make errors _explicit_ and handle them gracefully. Python has no way of saying "this function will throw these kinds of errors", so we use the `Result` type to communicate that instead, which informs callers on what sort of errors to expect and deal with:

```

def might_fail_but_no_idea_how() -> int:
  if random:
    throw BetYouDidntExpectThatError()
  return 665

# vs

def might_fail_in_known_ways() -> Result[int, RuntimeError]:
  if random:
    throw RuntimeError("now you can see this coming")
  return 665

```

This is especially useful when implementing these high-level pick and place workflows, since explicit errors make it easier for us to write _robust_ code that handles all error cases.

[Railway Oriented Programming]: https://blog.logrocket.com/what-is-railway-oriented-programming/

Looking towards the next sprint, it might be time to start implementing the camera and vision subsystems so that we can start testing out the full calibration and pick and place workflows on real hardware. Or maybe just implementing a useful simulation for them. 😎

#### Host

Common:

- Added the `glimmer.common.result` module along with `Result`, `Ok`, and `Err` types. These are helpful for explicitly communicating, typing, and handling errors.
- Added the `glimmer.common.math` package with specialized `Vec2D`, `Vec3D`, `BBox2D`, `BBox3D`, and `Angle` classes that use `Decimal` as the underlying numeric type.
- Added the `glimmer.common.typing` module and `IntrospectGenericBases` helper, which is used to aid metaprogramming via generic type arguments, which is used by the math classes.

Pick and place subsystem:

- Initial work on the pick and place subsystem, covering bits of functionality for high-level actions including moving around, homing, calibrating the xy offset, picking, placing, and discarding.

App:

- Made it so the app lists out subsystem thread names and icons after startup.
- Added a note about which subsystems share contexts.
- Hoisted the `rpc` subsystem's call to `create_asyncio_service` into `App.setup()`.

Tooling:

- Updated `ruff` to `0.6.0` and fixed some new lint issues.
- Updated dependencies `aiohttp`, `pydantic`, `pyright`, `pytest-asyncio`, `pytest`, and `python-ulid`.
- Removed `settings.json` and added it to `.gitignore`.

#### Client

- Modified the gallery so it shows workbench elements in their own section.
- Relaxed the `@typescript-eslint/no-non-null-assertion` lint rule in gallery files.
- Added `machine-connection.gallery.ts`, based on `machine-control-connection.gallery.ts`.
- Removed `machine-control-connection`, since it's now handled by the Settings workbench.
- Fixed text not being vertically aligned correctly in `<gl-text-field>`.

#### Docs

- Added a report on the the ZCGD cameras.

### August 2nd, 2024

If last sprint was the re-forging of the client architecture, this sprint is the same for the host. The newly minted `Fura` is the host's event bus and service manager, which now takes care of wrangling the subsystems and facilitating communication between them.

Fura takes inspiration from VSCode's extension API and Home Assistant's event bus. Moving the existing subsystems on top of Fura allowed us to simplify and improve the existing subsystems as Fura handles common patterns, lifecycle, and communication. Fura's design also led to the entire RPC subsystem being re-written to _relay_ events and commands through Fura instead of requiring every subsystem to define a class for RPC methods, removing a bunch of glue code!

With a clear and concise service, event, and command bus we've opened the door for higher-level workflows like, y'know, picking and placing. 🙂

#### Host

Fura:

- Added `glimmer.common.fura`, a centralized service manager and event bus.
- Moved all subsystems from the ad-hoc patterns based on `Registry` and `blinker` to Fura.

RPC:

- Re-implemented the RPC subsystem to relay commands and events from Fura through `JSON-RPC` over websockets, removing the need to explicitly define RPC methods via `@service` and `@method`.
- Removed all of the RPC `@service` classes from subsystems, as they're no longer needed!
- Allow JSON-RPC's `Method` to work with lambda functions, making it easier to automatically expose Fura commands.

MachineIO:

- Renamed the `gcodeio` subsystem to `machineio`.
- Made the `motion` and `photon` subsystems run within the same Fura service context as `machineio`, making it where these systems can more easily interact with each other as they all live in one thread now.
- Simplified the way that the `photon` and `motion` subsystems get access to `gcodeio`, `i2cio`, and `rs485io`.
- Made `machineio` save its `port` to settings whenever it successfully connects, removing the need for separately updating the settings.
- Fixed an issue where the controller simulator test would fail due to using old types for `read_position`.
- Fix bug where a port setting of "None" would cause weird behavior on startup.

Settings:

- Reworked `settings` subsystem's commands to work on one section at a time, instead of forcing clients to deal with plucking out the section they need.
- Reworked the `use_settings_section()` helper so that it returns both an event and a setter, making it easier for subsystems to consume settings.

Common:

- Added `Promise.from_callable()` and `Promise.from_future()` helpers.
- Added `Promise.trace_unhandled_rejection` to make it easier to report unhandled errors.
- Prevent deadlocks caused by calling `SequentialDispatcher.defer()` recursively, that is, within the context of a currently running `defer()`ed call.
- Removed `_DeferredCall` in favor of `Promise.from_callable()`.
- Added `use_contextvars` and `use_contextvars_decorator` helpers.
- When reporting lingering managed threads during shutdown, we now show the thread name instead of just the thread's native ID.
- Use `logging.info()` instead of `print()` when reacting to a `KeyboardInterrupt`, which fixes some wonkiness with the console output when terminating Glimmer.

Tooling:

- Updated `pyright` and `pytest` and fix type issues identified by pyright.

#### Client

- Updated stores to work with new RPC changes, mostly just updating the names of methods to match their host equivalents, including renaming `gcodeioStore` to `machineioStore`.
- Updated `settingsStore` to match new host implementation.
- Added new `<gl-settings-workbench-machine-connection>` element to handle configuring the machine's serial port and reporting connection status & issues.
- Fixed an issue with the `bundle` script that silently prevented the final `glimmer.js` file from being produced.
- Allow `subscribeOnConnect`'s callback to be `async`.
- Fixed an issue where a `<gl-text-field>` with long `value` would cause add-ons like toggles and badges to overflow.

#### Docs

- Moved camera evaluations to their own page

### July 20th, 2024

This sprint is the beginning of my journey to implement _Settings_. Not surprisingly, this first step towards the host having persistence and state necessitated improving the overall architecture of the host. Therefore, most of the changes here are focused on moving the host architecture closer to its final state. Unfortunately, that side quest meant that the main quest didn't make as much progress, but we did make **some** progress.

The main highlights of this sprint are the new subsystems on the host side and the new state manager on the client side. These improvements to the core architecture of the app will pay dividends as we work towards more and more complex features.

#### Client

Settings:

- Added initial `settingsStore` and workbench, along with skeleton components for machine and camera settings.

Yrsa:

- Implemented a new state manager, named `Yrsa`, to replace our previous barebones `Store` implementation. More details and further readings are [in the source](https://github.com/opulo-inc/lumen-control/blob/main/client/src/common/yrsa/index.ts). I also migrated all existing stores to Yrsa and removed the old implementation.

Bugfixes and improvements:

- Added `onConnect()`, `subscribeOnConnect()`, and `connectionCall` helpers for downstream users of `connectionStore`.
- Cleaned up initial creation of connection in `<GlApp>` and `<GlGallery>`.
- Added `<gl-field-group label>` attribute, which allows a single label for a group of controls.
- Fix RPC error when trying to call `photon.status` before the machine is connected.
- Re-worked the `<gl-feeder-floor-programmer>` to use a store rather than tracking complex state within the component.
- Fixed `<gl-feeder-control-feeder>`'s gallery.

Refactoring and cleanup:

- Moved `glimmer/base` to `glimmer/common`.
- Removed now unused `common/value-notifier.ts` and `common/observable.ts`.
- Removed unused `core/glimmer.ts` and `Glimmer` class.
- Removed unused `stores/root.ts`.
- Removed unused `stores/index.ts`.
- Split `stores/project.ts` into multiple files under `stores/project/`.
- Renamed `stores/machine.ts` to `stores/motion.ts` to match host.
- Added new `gcodeioStore` to match with the host-side `GCodeIOSubsystem`. Moved `motionStore`'s `connect` and `gcode_command` methods into the new store.
- Moved `src/components/app` to `src/app`, this makes `src/app` and `src/gallery` the two main entrypoints.
- Moved gallery styles from `gallery.ts` to separate `gallery.styles.ts`.

Tooling:

- Updated all dependencies.
- Ported all `scripts/` to TypeScript via `tsx`.
- Organized `tsconfig.json` to match the order in the reference docs.
- Revert `tsconfig.json` target to `es2022`, since `web-test-runner` doesn't seem to like `esnext`.
- Removed unused `scripts/esbuild-plugins/css-minify.ts`.
- Removed unused `typescript-lit-html-plugin`
- Wired up VSCode completion for design token CSS variables using `scripts/build-design-tokens.ts`.
- Reworked `stylelint` setup to be more useful and less obstructive:
    - Only runs against `*.styles.ts` files.
    - Swapped `stylelint-recess-order` with `stylelint-clean-order`, which better accommodates modern rules.
    - Added `stylelint-declaration-block-no-ignored-properties` plugin to detect conflicting rules.
    - Disabled VSCode's stylelint extension, since it unfortunately can't handle `.styles.ts` files correctly.
    - Switch config from `json` to `js` and added some expanatory comments.

#### Host

Architecture improvements:

- Large refactor of subsystems, including how they're constructed, how they interact with each other, and how they expose RPCs.
- The `App` now manages a `Registry` of all subsystems, this registry can be used by subservices to discover and talk to one another.
- Subsystems are now constructed and configured via `setup_subsystem` hooks and global events like `on_start` and `on_stop`.
- Subsystems expose global events (`blinker.Signal`s) for other subsystems to subscribe and react to.
- All subsystems now live in `glimmer/subsystems`.

Subsystems:

- Dispatcher:
    - Added `DispatcherSubsystem` to maintain a single dispatcher for dispatch RPCs into subsystems.
    - Added global `defer()` helper that passes calls to `DispatcherSubsystem`.
    - Remove use of `DeferredProxy` in other subsystems, since `defer()` can be used to push that logic out into the RPC handlers, which is an overall simpler approach.
- GCodeIO:
    - Moved all connection and gcode-sending logic out of the machine subsystem into a new `GCodeIOSubsystem`, which now has the `connect` and `send` methods.
    - Created `on_connected` and `on_disconnected` events and reworked other subsystems to use them.
    - Split `SerialGCodeIO` from `gcodeio.py` and into separate `_serial_gcodeio.py`.
    - Split `SerialTextIO` from `serialio.py` and into separate `_pyserial_serialio.py`.
    - Moved I2C functionality into the gcodeio subsystem and split `MarlinI2CIO` from `i2cio.py` into separate `_marlin_i2cio.py`.
    - Moved RS485 functionality into the gcodeio subsystem and split `MarlinRS485IO` from `rs485io.py` into separate `_marlin_rs485io.py`
    - Move i2c io into gcodeio subsystem
    - Add SerialGCodeIO.promise for tracking the on-going status of the connection
    - Use gcodeio.promise to watch for connection errors during operation
- Photon
    - Moved all photon-related logic out of the machine subsystem and in to a new `PhotonSubsystem`.
- Motion
    - Renamed machine subsystem to motion.
    - Moved `pca9545a`, and `xgzp6857d` drivers in to a `_drivers` submodule.
    - Split `LumenController` from `controller.py` and into separate `_lumen_controller.py`.
- RPC:
    - Added global `notify()` helper.
    - Removed now unused `BaseRPCService` and `RPCServerContext`.
    - Renamed all RPC `*Service` classes to `*RPC`, avoiding overloaded "service" terminology.
- Settings:
    - Initial, basic implemeation. Can save and load from a `.json` file and notify other subsystems when settings change.

Refactoring and cleanup:

- Moved test files from `tests/**/*.py` into the source tree, so now tests live next to the file they're testing. This matches the client.
- Moved `glimmer.machine.simulator` to `glimmer.simulator`.

Bugfixes & improvements:

- Allow passing a `Logger` instance into `WebAppRunner`.
- Gracefully handle `LookupError`s during `__rich_repr__` for `Registry` items.
- Fixed an issue where calling `notify()` during shutdown would raise an exception that prevented a clean exit.
- Fixed an issue where `jsonrpc.Request` with a single dictionary parameter would be deserialized incorrectly.
- Fixed an issue where `jsonrpc` incorrectly treated `ConnectionResetError` as fatal, since it happens normally during shutdown.
- Added a `Notification()` helper for `jsonrpc`.
- Removed the brittle, complex types in `jsonrpc`. While this change makes the JSON-RPC implementation less "sound", it is significantly less annoying to work. `jsonrpc` also has plenty of tests.
- Renamed `jsonrpc`'s `@service` decorator to `@group`, avoiding the use of the overloaded "service" term

Tooling:

- Updated `pyright` and `ruff` and fixed a few minor issues they identified.

#### Other

- Investigated and added [a writeup](tech-reports/camera-evaluations.md#elp-usbfhd01-arducam-5mp-ov5648) on new ELP and Arducam cameras.

### July 5th, 2024

Major:

- Common workbench functionality in `@glimmer/workbenches/base`
    - `EditorPlugin` & `EditorState`: Common `Store` functionality for managing editor state
    - `EditorController`: Common `LitElement` helpers for interacting with an editor
    - `EditorGroupPlugin`: Common `Store` functionality for managing the state of editor groups
    - `EditorGroupController`: Common `LitElement` helpers for interacting with groups of editors
    - Render helpers `renderTable()`, `renderSaveButton()`, `renderCancelButton()`
    - Event helper `makeItemActionHandler()`
    - Layout helper `<gl-workbench-layout>`
    - Replaced over use of custom `Event`s with store actions provided by the plugins
- Progress on workbenches
    - Finished up basic Boards workbench, including editing part and fiducial entries
    - Added basic workbench for editing Fiducial definitions
    - Added basic workbench for editing Vision scripts
    - Began work on "Project" workbench, but deferring for now.
    - Moved all workbenches into `@glimmer/workbenches`
- Improvements to state management
    - Changed `Store`'s constructor from `constructor(initial: Partial<T>)` to `constructor(initial: T)` which makes sure that stores always have a valid state, simplifying practical use as `store.state.property` can be used instead of `store.state?.property`
    - Added `Store.attachStore()` and `detachStore()` to allow a store to depend on another
    - Added `checkChangedKeys()` helper
    - Added `dispose()` to both `Store` and `ValueNotifier` to automatically clean up their resources
    - Added tests for `Store`
    - Reworked `@useStore` to allow Store instances on `LitElement`s to be changed instead of only one-time assignment
    - Removed `lit/external-state.ts` as it's now unused
    - Various small improvements to `observable`, `value-notifier`, and `store`
    - Updated all existing `Store`s to work with new changes

Added:

- Added helpers `asSet`, `SetLike`, `hasAny`, `asMap`, and `MapLike`
- Added scroll shadows to `<gl-miniscroll>`, used in `<gl-dynamic-tabs>`
- Added `--button-click` event for `<gl-button>` to simplify event delegation
- Added `checked-icon` for `<gl-button toggle>` to allow changing the icon when the button is active
- Added styling for scrollbars

Improvements & misc:

- Pulled common filler text used in test & gallery into `@glimmer/common/testing`
- Tweaked `<gl-dialog>` animations
- Changed Stylelint config to allow CSS variables to start with `_`, used to denote local/private variables
- Relaxed Eslint's `prefer-const` rule to allow for destructuring like `let [ismodified, isconst] = ...`
- Reworked `ProjectStore` to avoid using private `_state` from `Store`
- Added some technical terms to the spelling dictionary
- Various fixes to formatting and typos

### June 20th, 2024

#### Host

- Added `BaseRPCService.setup()` to allow RPC services to setup `ContextVars` for async tasks.
- Wired up `Project` "item updated" events to the RPC service.
- Use a discriminated union for the `Project`'s item models, allowing them to be deserialized to the correct class.

#### Client

Major:

- Reorganized existing functionality (connect to machine, gcode console, axes control, etc.) into a single "Debug" workbench.
- First, rough pass at the "Parts" workbench, which lets the user manage part definitions within the project.
- First, rough pass at the "Boards" workbench, which lets the user manage board definitions within in the project.
- Started building common "Workbench" functionality and patterns.

Added:

- Added `<gl-dynamic-tabs>`, which is designed to handle tabs that are created and changed based on user interaction, like those in a text editor.
- Added `<gl-dialog>`, which is a modal dialog for alerts, confirmations, etc.
- Added `<gl-field-group>`, which handles displaying multiple form fields together and displaying validation errors for the whole group.
- Added `<gl-theme>`, which applies our design tokens as css variables.
- Reduced dependency on Shoelace, replacing the following elements with new elements:
    - `<sl-copy>` with `<gl-copy-to-clipboard>`
    - `<sl-alert>` with `<gl-message>`
    - `<sl-card>` with `<gl-panel>`
    - `<sl-switch>` with `<gl-switch>`
    - `<sl-range>` with `<gl-range>`
    - `<sl-tab`>, `<sl-tab-group>`, & `<sl-tab-panel>`, as we no longer use tabbed navigation.
- Implemented a variant of the Invokers proposal, giving buttons (& similar elements) the ability to invoke an action on another element, such as opening a dialog or toggling a submenu.
- Added the `findTarget()`, `iterateRoots()`, and `getRootElement()` to help elements find other elements across shadow DOM boundaries, especially useful for Invokers.
- Added the `spreadEvents` Lit directive, which makes mapping multiple events a little easier.
- Added `unflatten()` to help with processing form data.
- Added `isMap()` and `asMap()` helpers.

Improvements & misc:

- Reorganized the project structure a little:
    - Moved `src/base/lit` to `src/lit`
    - Moved `src/base` to `src/common`
    - Moved `src/core` to `src/stores`
    - Moved `src/ui/elements` to `src/elements`
    - Moved `src/ui/gallery` to `src/gallery`
    - Moved `src/ui/design-tokens` to `src/design-tokens`
    - Moved `src/ui/components` to `src/components`
    - Moved `src/ui/glimmer-element` to `src/elements/base`
    - Moved events out of element/component class files into their own `{component}.events.ts` files.
- Split up `design-token` css and galleries into logical modules
- Gallery automatically discovers `*.gallery.ts` files, removing the need to manually register new galleries.
- Pulled common field functionality into `renderFieldLabel()` and `renderFieldError()` helpers.
- Minor fixes/improvements to the gallery, `<gl-icon>`, `<gl-debug-rpc>`, `<gl-stack>`, `<gl-text-field>`, `<gl-combobox>`, `<gl-debug-show-object>`, `<gl-sidenav>`, `<gl-popover>`, `<gl-dropdown>`, `<gl-menu>`, `<gl-miniscroll>`, `<gl-button>`, `Selectable`, `RouteController`, `KeyboardNavigation`, `FormAssociated` ...
- Removed styles for targeting now unused Shoelace elements.
- Cleaned up references to Shoelace design tokens.
- Cleaned up unused/underused code.
- Cleaned up imports.
- Fixed various stylelint issue, largely just related to the order of properties.
- Fixed up our VSCode snippets.
- Added dependency on `ulid` for generating ULIDs for new items on the client.
- Upgraded dependencies, including upgrading to Node 22.3, TypeScript 5.2.2 and eslint 9.

### June 7th, 2024

#### Host

- Added dependency on `python-ulid` for data model primary keys.
- Initial, incomplete pass at `datamodel` for the high-level `Project` container, including stub models for boards, parts, and fiducials and `ProjectActions` to encapsulate modifications to the `Project`'s data.
- Added example `Project` data in `datamodel/demo.py`.
- Initial, incomplete wiring of `Project` to the client via `ProjectSubsystem` and `ProjectRPCService`.

#### Client

- Lit
    - Improvements to keyboard focus, including events as well as scrolling focused items into view automatically, such as items in `<gl-menu>`.
- Elements
    - Improvements to `<gl-popover>`, such as automatically anchoring to the parent element, overlay transitions to avoid layout thrashing.
    - Improvements to `<gl-menu>`, such as improved sub menu behavior.
    - Added `<gl-dropdown-menu>`, combining `<gl-button>` with a `<gl-menu>`.
    - Improvements to `<gl-button-group>`, including the `align` attribute and fixing a bug where it always thought it was a dropdown.
    - Some minor tweaks to table styling.
    - Some minor tweaks to shell elements (`<gl-shell>`, `<gl-title-bar>`, `<gl-activity-bar>`, etc.), including pulling out common design tokens, style modifications, and fixing some issues with overflow and scrolling.
- Core
    - Added `projectStore`, providing initial, incomplete wiring to host-side project data.
- Components
    - Added the shell elements (`<gl-shell>`, `<gl-title-bar>`, `<gl-activity-bar>`, etc.) to `<gl-app>`, as well as wired up basic routing.
    - Added rudimentary `<project-*>` elements to display project data on the client. Very incomplete, very much not representative of the final UI or UX.

### May 27th, 2024

#### Host

- Improvements to Photon protocol implemention, including feeder floor programming support in both the protocol library and simulator
- Fixed an instance where tests would occasionally warn about cancelled tasks

#### Client

Meta:

- Added list of recommended extensions for VSCode
- Moved some items in `elements` to `components`, seperating baseline building-block elements and glimmer-specific application components.
- Added `stylelint` configuration and linting
- Added dependency on `@lit-labs/observer`, required by `<gl-miniscroll>`
- Added dependency on `@floating-ui/dom`, required for `<gl-popover>`
- Various bits of cleanup and reorganization

Base:

- Added `eventSpy` test helper

Lit:

- Added shortcuts `@element`, `@attribute`, `@booleanAttribute`, and more
- Added validity reporting to `form-associated`
- Added `SlotPresenceController`
- Added `KeyboardNavigationController`
- Improved `selectable` to work with keyboard navigation, add `selectionCallback`, and prevent clicks on disabled and inert items

Core:

- Wired up feeder floor programming RPC methods

Elements:

- Added `design-tokens`, global style properties for controlling the overall visual appearance. Exposed a subset of these properties to both TypeScript and CSS, and a gallery page for viewing the tokens
- Removed most usage of Shoelace design tokens, instead relying on our design tokens
- Added a set of semantic and primitive color design tokens derived from Tailwind
- Added `<gl-text-field>`, a customized text field supporting inline toggle and action buttons, along with comprehensive gallery and tests
- Added `<gl-button>`, a customized button with Glimmer-specific functionality such as loading states, toggle states, semantic and functional variants, grouping with `<gl-button-group>`, popovers, and integration with `<gl-text-field>` and `<gl-icon>`
- Replaced usage of `<sl-input>` and `<sl-button>` with `<gl-text-field>` and `<gl-button>` respectively
- Exposed more flexbox options through `<gl-stack>`'s attributes, including `reverse`, `wrap`, `justify-content`, `align-content`, `align-items`, `align-self`, `grow`, and `shrink`.
- Reworked how `Padding` and `Spacing` helper attributes work
- Added `<gl-icon spin>` so that any icon can be animated as spinning, removing our dependency on `<sl-spinner>`
- Added `<gl-badge>`, a customized text "badge" that integrates well with `<gl-text-input>` and removed usage of `<sl-badge>`
- Added `<gl-sidenav-divider>` and `<gl-sidenav-header>`
- Added `<gl-miniscroll>`, a utility element that provides scroll controls instead of a scrollbar
- Initial, incomplete pass at UI shell, including `<gl-shell>`, `<gl-activity-bar>`, `<gl-status-bar>`, and `<gl-title-bar>`
- Initial pass at `<gl-combobox>`, a form element for selection and autocomplete
- Initial pass at `<gl-popover>`, used for dropdown menus, combobox selection, and any elements that need to "float" above the UI
- Some improvements to `<gl-menu>` and `<gl-menu-item>`, though still incomplete.

Components:

- Further implemented feeder controls, including:
    - `<gl-feeder-control>` as a container
    - `<gl-feeder-controls-feeders>` for discovering and picking feeders
    - `<gl-feeder-control-feeder>` for controling a specific feeder
    - `<gl-feeder-control-floor-programmer>` for programming feeder floor addresses

### May 10th, 2024

#### Host

- Added `RS485` implementation and tests, working from vignette code and Marlin.
- Added `Photon` protocol implementation and tests, working from vignette code and Photon firmware.
- Added `Photon` support to the simulator, along with extended commands `REMOVE_FEEDER`, `ADD_FEEDER`, `REMOVE_ALL_FEEDERS` and `ADD_ALL_FEEDERS`.
- Added full simulator-based integration tests for `Photon`.
- Added basic RPC service for `Photon`, along with `PhotonState` and `FeederState`.
- Reworked `Controller`'s light control methods from separate `enable_light`/`disable_light` to a single `set_light` method.
- Moved pytest fixtures for the simulator into `conftest.py` so they can be used by multiple test files.
- Changed the JSONRPC `@method` decorator to more strictly type check the decoratored method's return value. This helps avoid some inscrutable errors when returning a type that can't be serialized to JSON.
- Updated `pydantic` dependency to `2.7.1`.

#### Client

Meta:

- Switched to package alias imports instead of nested relative imports, for example, `@glimmer/base/thing` instead of `../../base/thing`.
- Silenced Lit's devmode warning when running tests, since we _want_ Lit in devmode during tests.
- Added test groups so we can run only specific tests, for example, `npm run test -- --group value-notifier`.
- Added workaround for issue with running test concurrently.
- Be more consistent about test suite names.
- Added dependency on `@ctrl/tinycolor` for parsing and manipulating colors, which is also used by Shoelace.
- Remove unneeded `event-typing` helpers, since it's easier and better practice to subclass `Event` than use `CustomEvent`.
- Added `copyright`, `component`, `component-styles`, and `component-gallery` VSCode snippets to help with creating new files.

Base:

- Added `RecordNotifier`, which is used to provide change notifications on plain objects (`Record`s).
- Added `@observableRecord` as sugar for having a property that's backed by `RecordNotifier`.
- Added `Store` which builds on `RecordNotifier` to provide a basic reactive _store_ base class.
- Added `mouse` testing helper for simulating user-initiated mouse interactions.

Lit:

- Made `@externalState()` work without specifying a specific property on the target state object.
- Renamed `@externalState()`'s `changed` argument to `changedKey` for clarity and consistency with Lit.
- Added `query.ts` helpers for access to the functionality in Lit's `@query`, `@queryAll`, `@queryAssignedElements`, etc. decorators without having to actually use the decorators.
- Added `AnchorLike` mixin and `AnchorProxyController` to provide common properties and behavior for custom elements that act like `<a>` tags.
- Added `SelectionController`, `HasSingleSelection`, `HasMultiSelection`, and `HasSingleOrMultiSelection` to provide common behavior for custom elements that have selectable children.

Core:

- Re-organized `core` into a set of `Store`s (`HostStore`, `MachineStore`, etc.) to simplify state management.
- Remove now unused `@glimmerState` decorator.
- Reworked light control RPC methods from `enableLight()`/`disableLight()` to `setLight()`, matching the host.
- Added `PhotonStore`.

Elements:

- Reworked all elements that use Glimmer's state to use the new `Store`s.
- Added helpers for elements that have a `spacing` or `padding` attribute, for example, `<gl-stack spacing="xs">`.
- Hoisted external state out of `<gl-connecting-to-host>`, simplifying it.
- Added incomplete `<gl-menu>`, which will eventually be used for selection menus.
- Added `<gl-sidenav>`, a nestable, collapsable, vertically stacked navigation component.
- Changed the element gallery to use `<gl-sidenav>` instead of `<sl-tree>`.
- Added `<gl-machine-control-lights>` for controlling the camera lights.
- Started on `<gl-feeder-control>` for interacting with feeders, very incomplete at this point.

### April 26th, 2024

#### Host

Signals:

- Added dependency on Blinker for Signals/events
- Added signals for `MachineState` and `ControllerState` change

RPC:

- Added support for JSON-RPC notifications via `notify`
- Added `RPCServerContext` with `notify()` so RPC methods can send notifications
- Added `event.heartbeat` notification
- Added `event.machine.state` notification

I2C & pressure sensors:

- Added `I2C` class for I2C communication over Marlin
- Added `XGZP` pressure sensor driver
- Added `PCA` I2C mux driver
- Added `machine.pressure` RPC
- Added I2C, PCA, and XGZP support in the simulator, along with the `SIMULATE_PRESSURE` command

#### Client

Meta:

- Moved tests alongside their files, e.g.: `jsonrpc/connection.ts`'s test is now at `jsonrpc/connection.test.ts`
- Moved each element into its own folder with separate styles. Element folders contain:
    - `{element}.ts`: element class definition
    - `{element}.styles.ts`: element styles
    - `{element}.gallery.ts`: element gallery configuration
    - `{element}.test.ts`: element tests
    - `index.ts`: exports the element class
- Tooling configuration changes
    - Changed formatter line length to 120 characters
    - Support package-relative imports
- Cleaned up deeply nested relative imports to use package-relative imports, e.g., `../../base/string` becomes `base/string`.

JSON-RPC:

- Added support for notifications via `Connection.subscribe()`
- Added the `ConnectionStub` helper to make testing easier
- Made `call`, `subscribe`, and `stub` generic on the result type, eliminating typecasts in calling code
- Refactored into multiple files

Base:

- Added `Set` operations, some `String` helpers, and `Object` helpers
- Added rudimentary `ValueNotifier` and `@observable` for attaching events to object properties

Lit:

- Added `HasElementInternals`, `IsFormAssociated`, and `HasSubForm` mixins for custom form control elements
- Added `@watch` and `IsWatchable` for quick callbacks property changes
- Added `@externalState` for binding Lit reactive properties to external state
- Added `RouteController` for encapsulating the pattern of swapping out an element's content based on a "route" and `LocationHashSource` to tie it to the window's URL
- Added typed `LitElement` mixins for better TypeScript integration when using mixins
- Added `aliases` to make importing Lit stuff easier

Core:

- Added element gallery (`/gallery.html`) for testing/demoing elements
- Added `host` and `machine` RPC clients
- Added base `GlimmerElement` class and styles which serves as the base class for all of our custom elements
- Added `@glimmerState` for reacting to changes to `Glimmer`'s state
- Added type helpers for `CustomEvent`/`GlEvent`

Shoelace:

- Added `<gl-icon>` support for buttons and inputs
- Added common styles for form controls
- Added common styles for tab groups

Elements:

- `<gl-icon>` which provides Material Symbols
- `<gl-list>`, `<gl-stack>`, `<gl-center>`, `<gl-columns>` for layout
- `<gl-debug-show-object>` for debugging
- `<gl-debug-rpc>` to show RPCs
- `<gl-connecting-to-host>` to cover the screen until the client connects to the host
- `<gl-console-output>` for debugging
- `<gl-gcode-console>` for directly interacting with the controller
- `<gl-machine-control>` as a host for all machine controls
- `<gl-machine-control-connection>` for connecting to the controller
- `<gl-machine-control-axes>` for controlling the machine's axes
- `<gl-machine-control-pneumatics>` for controlling the machine's pneumatics
