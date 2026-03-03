# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from .last_action import LastAction, LastActionType


def test_description():
    assert LastAction(LastActionType.DONE).description == "Done"
    assert LastAction(LastActionType.STARTED_FLIGHT).description == "Started flight"
    assert LastAction(LastActionType.CANCELLED_FLIGHT).description == "Cancelled flight"
    assert LastAction(LastActionType.FINISHED_FLIGHT).description == "Finished flight"

    assert LastAction(LastActionType.STARTED_BOARD, "B1").description == "Started B1"
    assert LastAction(LastActionType.FINISHED_BOARD, "B1").description == "Finished B1"
    assert LastAction(LastActionType.CANCELLED_BOARD, "B1").description == "Cancelled B1"
    assert LastAction(LastActionType.SKIPPED_BOARD, "B1").description == "Skipped B1"
    assert LastAction(LastActionType.RESET_BOARD, "B1").description == "Reset B1"

    assert LastAction(LastActionType.STARTED_PLACEMENT, "B1", "P1").description == "Started B1 : P1"
    assert LastAction(LastActionType.FINISHED_PLACEMENT, "B1", "P1").description == "Finished B1 : P1"
    assert LastAction(LastActionType.CANCELLED_PLACEMENT, "B1", "P1").description == "Cancelled B1 : P1"
    assert LastAction(LastActionType.SKIPPED_PLACEMENT, "B1", "P1").description == "Skipped B1 : P1"
    assert LastAction(LastActionType.RESET_PLACEMENT, "B1", "P1").description == "Reset B1 : P1"

    assert LastAction(LastActionType.STARTED_FEEDING, "B1", "P1").description == "Started feeding B1 : P1"
    assert LastAction(LastActionType.FED, "B1", "P1").description == "Fed B1 : P1"
    assert LastAction(LastActionType.FEED_FAILED, "B1", "P1").description == "Failed to feed B1 : P1"
    assert LastAction(LastActionType.TOOKOVER_FEED, "B1", "P1").description == "Tookover feed B1 : P1"
    assert LastAction(LastActionType.CONFIRMED_FED, "B1", "P1").description == "Confirmed fed B1 : P1"
    assert LastAction(LastActionType.ABANDONED_FEED, "B1", "P1").description == "Abandoned feed B1 : P1"

    assert LastAction(LastActionType.STARTED_PICKING, "B1", "P1").description == "Started picking B1 : P1"
    assert LastAction(LastActionType.PICKED, "B1", "P1").description == "Picked B1 : P1"
    assert LastAction(LastActionType.PICK_FAILED, "B1", "P1").description == "Failed to pick B1 : P1"
    assert LastAction(LastActionType.TOOKOVER_PICK, "B1", "P1").description == "Tookover pick B1 : P1"
    assert LastAction(LastActionType.CONFIRMED_PICKED, "B1", "P1").description == "Confirmed picked B1 : P1"
    assert LastAction(LastActionType.ABANDONED_PICK, "B1", "P1").description == "Abandoned pick B1 : P1"
    assert LastAction(LastActionType.ADJUSTED_PICK_POSITION, "B1", "P1").description == "Adjusted pick position B1 : P1"

    assert LastAction(LastActionType.STARTED_ALIGNING, "B1", "P1").description == "Started aligning B1 : P1"
    assert LastAction(LastActionType.ALIGNED, "B1", "P1").description == "Aligned B1 : P1"
    assert LastAction(LastActionType.ALIGN_FAILED, "B1", "P1").description == "Failed to align B1 : P1"
    assert LastAction(LastActionType.TOOKOVER_ALIGN, "B1", "P1").description == "Tookover align B1 : P1"
    assert LastAction(LastActionType.CONFIRMED_ALIGNED, "B1", "P1").description == "Confirmed aligned B1 : P1"
    assert LastAction(LastActionType.ABANDONED_ALIGN, "B1", "P1").description == "Abandoned align B1 : P1"
    assert LastAction(LastActionType.ADJUSTED_ALIGN_OPTIONS, "B1", "P1").description == "Adjusted align options B1 : P1"
    assert LastAction(LastActionType.ADJUSTED_PART_POSE, "B1", "P1").description == "Adjusted part pose B1 : P1"

    assert LastAction(LastActionType.STARTED_PLACING, "B1", "P1").description == "Started placing B1 : P1"
    assert LastAction(LastActionType.PLACED, "B1", "P1").description == "Placed B1 : P1"

    assert LastAction(LastActionType.STARTED_DISCARDING, "B1", "P1").description == "Started discarding B1 : P1"
    assert LastAction(LastActionType.DISCARDED, "B1", "P1").description == "Discarded B1 : P1"
