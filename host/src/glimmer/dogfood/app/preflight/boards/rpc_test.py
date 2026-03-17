# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator, Callable

import pytest
import pytest_asyncio

from glimmer.dogfood.app import job
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.managed_images.store import SupportsSaveImageStub
from glimmer.dogfood.app.preflight.fiducial.machine import IMachine, create_machine_stub
from glimmer.dogfood.common import datastore, rpc

from . import model
from .rpc import BoardCheck, Check, create_controllers
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def store(example_job: job.Job) -> datastore.Memory:
    store = datastore.Memory()
    with store.writer(silent=True) as s:
        s.save(example_job)
        s.save(
            model.Check.create(
                boards=list(example_job.enabled_boards),
            )
        )
    return store


@pytest.fixture
def confirmed_boards(store: datastore.Memory) -> None:
    boards = [board_check.board for board_check in store.get(model.Check).boards]

    for board in boards:
        for fiducial in board.fiducials.values():
            fiducial.confirmed_position = fiducial.position

        board.pose = board.calculate_pose()
        board.is_pose_confirmed = True

        assert board.is_ready_for_flight is True

    with store.writer(silent=True) as s:
        s.save(
            model.Check.create(
                boards=boards,
            )
        )


@pytest.fixture
def image_saver() -> SupportsSaveImageStub:
    return SupportsSaveImageStub()


@pytest.fixture
def create_service(
    machine: IMachine,
    store: datastore.Memory,
    image_saver: SupportsSaveImageStub,
) -> Callable[[], Service]:
    def factory():
        return Service(
            machine=machine,
            store=store,
            images=image_saver,
        )

    return factory


@pytest_asyncio.fixture
async def client(create_service: Callable[[], Service]) -> AsyncGenerator[rpc.TestClient]:
    async with rpc.create_test_client(create_controllers(create_service=create_service)) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("preflight.boards.get", result_type=Check)
    assert check.state == "initial"
    assert check.current_board is None
    assert len(check.boards) == 1
    assert check.is_optional is False


@pytest.mark.asyncio
async def test_check_all_flow(
    client: rpc.TestClient,
    create_service: Callable[[], Service],
    store: datastore.Memory,
    generated_output: GeneratedOutputFixture,
):
    check = await client.call("preflight.boards.start", result_type=Check)

    assert check.state == "checking_boards"
    assert check.current_board == "ring-light"
    assert check.is_done is False
    assert check.is_all_boards_done is False
    generated_output.save_numbered(check.state, check)

    board_names = [board.name for board in check.boards]

    for n, board_name in enumerate(board_names):
        board = await client.call("preflight.board.get", result_type=BoardCheck)
        assert board.name == board_name
        assert board.state == "checking_fiducials", "should advance to checking fiducials automatically"
        assert board.current_fiducial == "FID1"
        assert board.is_all_fiducials_done is False
        assert board.has_calculated_pose is False
        assert board.is_done is False
        generated_output.save_numbered(f"{check.state}-{n}-{board.state}.board", board)

        fiducial_names = [fiducial.name for fiducial in board.fiducials]

        for fiducial_name in fiducial_names:
            board = await client.call("preflight.board.get", result_type=BoardCheck)
            assert board.current_fiducial == fiducial_name

            # NOTE: Bypassing fiducial RPC stuff, since it's tested in its own module.
            fiducial_service = create_service().current_fiducial
            assert fiducial_service is not None
            assert fiducial_service.get().name == fiducial_name
            assert fiducial_service.get().state == "started"

            fiducial_service.move_to_initial()
            fiducial_service.confirm_manual()

        board = await client.call("preflight.board.get", result_type=BoardCheck)
        assert board.state == "ready"
        assert board.current_fiducial is None
        assert board.is_all_fiducials_done is True
        assert board.has_calculated_pose is True
        assert board.is_done is False
        generated_output.save_numbered(f"{check.state}-{n}-{board.state}.board", board)

        await client.call("preflight.board.confirm")

        assert store.singleton_save_counts[job.Job] == n + 1, "job should be saved after each board confirmation"

    # All boards should now be done.
    check = await client.call("preflight.boards.get", result_type=Check)
    assert check.state == "ready"
    assert check.current_board is None
    assert check.is_all_boards_done is True
    generated_output.save_numbered(check.state, check)

    check = await client.call("preflight.boards.confirm", result_type=Check)

    assert check.is_done is True
    assert check.state == "done"
    assert check.outcome == "completed"
    generated_output.save_numbered(check.state, check)


@pytest.mark.asyncio
async def test_skip_all_flow(
    confirmed_boards,
    client: rpc.TestClient,
    store: datastore.Memory,
    generated_output: GeneratedOutputFixture,
):
    check = await client.call("preflight.boards.start", result_type=Check)

    assert check.state == "ready", "should skip directly to ready state if all boards are ready for flight"
    assert check.current_board is None
    assert check.is_optional is True, "should be optional since all boards are ready for flight"
    generated_output.save("optional", check)

    check = await client.call("preflight.boards.skip", result_type=Check)

    assert check.state == "done", "check should be done after skipping"
    assert check.outcome == "skipped"
    generated_output.save("skipped", check)

    assert store.singleton_save_counts[job.Job] == 0, "job should not be saved when skipping"


@pytest.mark.asyncio
async def test_optional_skip_individual_flow(
    confirmed_boards,
    client: rpc.TestClient,
    store: datastore.Memory,
    generated_output: GeneratedOutputFixture,
):
    check = await client.call("preflight.boards.start", result_type=Check)
    check = await client.call("preflight.boards.start_checking", result_type=Check)

    assert check.state == "checking_boards"
    assert check.current_board is not None, "should be checking a board"
    assert check.is_optional is False, "should no longer be optional once checking has started"

    board_names = [board.name for board in check.boards]

    for n, board_name in enumerate(board_names):
        board = await client.call("preflight.board.get", result_type=BoardCheck)
        assert board.name == board_name

        board = await client.call("preflight.board.start", result_type=BoardCheck)

        assert board.is_ready_for_flight is True
        assert board.is_optional is True
        generated_output.save_numbered(f"optional-{n}-{board.state}", board)

        await client.call("preflight.board.skip")

    check = await client.call("preflight.boards.get", result_type=Check)
    assert check.state == "ready"
    assert check.current_board is None
    assert check.is_all_boards_done is True

    check = await client.call("preflight.boards.confirm", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed", "should still be completed as long as the whole check wasn't skipped"

    assert store.singleton_save_counts[job.Job] == 0, "job should not be saved when skipping individual boards"
