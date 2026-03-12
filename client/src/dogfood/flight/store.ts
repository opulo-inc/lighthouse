/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import * as yrsa from "@glimmer/common/yrsa";
import { create } from "@glimmer/rpc/controller";

import type { DetectionOptions, Flight, PausePoint, Placement, TakeoverState, Vec2, Vec3 } from "./schema";

const { store, mutate, query, isBusy } = create<Flight>("flight", {
    autopilot_state: "initial",
    pause_points: [],
    pause_on_fail: false,
    paused_on: null,
    state: "not_started",
    outcome: null,
    timespan: null,
    boards: [],
    current_board: null,
    current_board_state: null,
    current_placement: null,
    last_action: null,
    next_action: null,
});

export { isBusy, store };

export const selectors = {
    placements: store.select((s) => {
        return s.boards.flatMap((board) => board.placements);
    }),
    /* NOTE: These selectors might be useful to eventually move into the host */
    totalPlacementCount: store.select((s) => {
        return s.boards.reduce((count, board) => count + board.placements.length, 0);
    }),
    completedPlacementCount: store.select((s) => {
        return s.boards.reduce((count, board) => {
            return count + board.placements.filter((placement) => placement.state == "done").length;
        }, 0);
    }),
    currentPlacementActions: store.select((s): CurrentPlacementActions => {
        const state = s.current_placement?.state;
        switch (state) {
            case "not_started":
            case "started":
            case "feeding":
            case "picking":
            case "aligning":
            case "placing":
            case "discarding":
            case "discarded":
                return { cancel: true };
            case "fed":
            case "feed_failed":
                return { cancel: true, retryFeed: true, takeoverFeed: true };
            case "picked":
            case "pick_failed":
                return { cancel: true, retryFeed: true, retryPick: true, takeoverPick: true };
            case "aligned":
            case "align_failed":
                return { cancel: true, retryFeed: true, retryPick: true, retryAlign: true, takeoverAlign: true };
            default:
                return {};
        }
    }),
    /* A map of pause points for specific placements at specific states, used for the placements table */
    placementsPausePoints: store.select((s) => {
        const result: Record<string, PausePoint> = {};
        for (const pp of s.pause_points) {
            result[`${pp.board}:${pp.placement}:${pp.type}`] = pp;
        }
        return result;
    }),
    /* Which takeover screen to show, if any */
    takeoverScreen: store.select((s): TakeoverState | null => {
        return s.current_placement?.takeover_state ?? null;
    }),
};

export type CurrentPlacementActions = {
    cancel?: boolean;
    retryFeed?: boolean;
    takeoverFeed?: boolean;
    retryPick?: boolean;
    takeoverPick?: boolean;
    retryAlign?: boolean;
    takeoverAlign?: boolean;
};

export const actions = {
    async get() {
        return await query<Flight>("get");
    },
    async getPlacement(board_name: string, placement_name: string) {
        return await query<Placement>("get_placement", { board_name, placement_name });
    },
    /* Autonomous */
    async pause() {
        return await mutate("pause");
    },
    async resume() {
        return await mutate("resume");
    },
    async addPausePoint(pause_point: PausePoint) {
        return await mutate("add_pause_point", { pause_point });
    },
    async removePausePoint(pause_point: PausePoint) {
        return await mutate("remove_pause_point", { pause_point });
    },
    async setPauseOnFail(enabled: boolean) {
        return await mutate("set_pause_on_fail", { enabled });
    },
    /* Step-by-step */
    async advance() {
        return await mutate("advance");
    },
    async cancel() {
        return await mutate("cancel");
    },
    async cancelBoard() {
        return await mutate("cancel_board");
    },
    async cancelPlacement() {
        return await mutate("cancel_placement");
    },
    async skipBoard(board_name: string) {
        return await mutate("skip_board", { board_name });
    },
    async skipPlacement(board_name: string, placement_name: string) {
        return await mutate("skip_placement", { board_name, placement_name });
    },
    async resetBoard(board_name: string) {
        return await mutate("reset_board", { board_name });
    },
    async resetPlacement(board_name: string, placement_name: string) {
        return await mutate("reset_placement", { board_name, placement_name });
    },
    /* Operator-in-the-loop */
    async retryFeed() {
        return await mutate("retry_feed");
    },
    async takeoverFeed() {
        return await mutate("takeover_feed");
    },
    async confirmFed() {
        return await mutate("confirm_fed");
    },
    async abandonFeed() {
        return await mutate("abandon_feed");
    },
    async retryPick() {
        return await mutate("retry_pick");
    },
    async takeoverPick() {
        return await mutate("takeover_pick");
    },
    async confirmPicked() {
        return await mutate("confirm_picked");
    },
    async abandonPick() {
        return await mutate("abandon_pick");
    },
    async moveToInitialPickPosition() {
        return await mutate("move_to_initial_pick_position");
    },
    async adjustPickPosition(position: Vec3) {
        return await mutate("adjust_pick_position", { position });
    },
    async enableVacuum() {
        return await mutate("enable_vacuum");
    },
    async disableVacuum() {
        return await mutate("disable_vacuum");
    },
    async discard() {
        return await mutate("discard");
    },
    async retryAlign() {
        return await mutate("retry_align");
    },
    async takeoverAlign() {
        return await mutate("takeover_align");
    },
    async confirmAligned() {
        return await mutate("confirm_aligned");
    },
    async abandonAlign() {
        return await mutate("abandon_align");
    },
    async adjustDetectionOptions(options: DetectionOptions) {
        return await mutate("adjust_detection_options", { options });
    },
    async adjustPartPose(offset: Vec2, rotation: number) {
        return await mutate("adjust_part_pose", { offset, rotation });
    },
};

export const placementDetailsStore = yrsa.create(() => {
    return {
        boardName: null as string | null,
        placementName: null as string | null,
        placement: null as Placement | null,
        pending: false,
    };
});

export const placementDetailsActions = {
    async get(boardName: string, placementName: string) {
        const { set, get } = placementDetailsStore;
        const current = get();

        let placeholder = null;

        // If we're looking at the same placement, keep the existing data while updating.
        if (current.placement && current.boardName === boardName && current.placementName === placementName) {
            placeholder = current.placement;
        }

        set({ boardName, placementName, pending: true, placement: placeholder });

        const result = await query<Placement>("get_placement", {
            board_name: boardName,
            placement_name: placementName,
        });

        set({ boardName, placementName, pending: false, placement: result });
    },
    async refresh() {
        const { boardName, placementName } = placementDetailsStore.get();
        if (boardName && placementName) {
            await placementDetailsActions.get(boardName, placementName);
        }
    },
    clear() {
        placementDetailsStore.set({ pending: false, placement: null, boardName: null, placementName: null });
    },
};

/**
 * TODO: HACK:
 * When the operator is viewing placement details, it's possible that those details will change as the flight
 * progresses, so we must update the details when that happens.
 *
 * This is a bit of an inefficient way to do it, as it will re-fetch the placement details on *any* update to the flight
 * store. Ideally, the host would emit a more specific event that we could listen to, but this will work for the time
 * being. In practice this isn't too awful, since a single placement's details isn't too heavy and this doesn't do
 * anything if no placement details are currently being viewed.
 */
store.subscribe(async () => {
    await placementDetailsActions.refresh();
});
