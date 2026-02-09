/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import { createHostStore } from "@glimmer/dogfood/stores";

import type { DetectionOptions, Flight, PausePoint } from "./schema";

const { store, promises, call } = createHostStore<Flight>("flight", {
    runner_state: "initial",
    pause_points: [],
    pause_on_fail: false,
    paused_on: null,
    state: "not_started",
    outcome: null,
    boards: [],
    current_board: null,
    current_board_state: null,
    current_placement: null,
    current_placement_state: null,
    last_action: null,
    next_action: null,
});

export { promises, store };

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
        const state = s.current_placement_state;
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
    /* A maps of pause points for specific placements at specific states, used for the placements table */
    placementsPausePoints: store.select((s) => {
        const result: Record<string, PausePoint> = {};
        for (const pp of s.pause_points) {
            result[`${pp.board}:${pp.placement}:${pp.type}`] = pp;
        }
        return result;
    }),
    takeoverScreen: store.select((s) => {
        switch (s.current_placement_state) {
            case "operator_feed":
                return "feed";
            case "operator_pick":
                return "pick";
            case "operator_align":
                return "align";
            default:
                return null;
        }
    }),
    currentPlacement: store.select((s) => {
        /* TODO: This is pretty inefficient, but fine for now */
        if (!s.current_board || !s.current_placement) return null;
        const board = s.boards.find((b) => b.name === s.current_board);
        if (!board) return null;
        const placement = board.placements.find((p) => p.name === s.current_placement);
        return placement ?? null;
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
        return await call<Flight>("get");
    },
    /* Autonomous */
    async pause() {
        return await call("pause");
    },
    async resume() {
        return await call("resume");
    },
    async addPausePoint(pause_point: PausePoint) {
        return await call("add_pause_point", { pause_point });
    },
    async removePausePoint(pause_point: PausePoint) {
        return await call("remove_pause_point", { pause_point });
    },
    async setPauseOnFail(enabled: boolean) {
        return await call("set_pause_on_fail", { enabled });
    },
    /* Step-by-step */
    async advance() {
        return await call("advance");
    },
    async cancel() {
        return await call("cancel");
    },
    async cancelBoard() {
        return await call("cancel_board");
    },
    async cancelPlacement() {
        return await call("cancel_placement");
    },
    async skipBoard(board_name: string) {
        return await call("skip_board", { board_name });
    },
    async skipPlacement(board_name: string, placement_name: string) {
        return await call("skip_placement", { board_name, placement_name });
    },
    /* Operator-in-the-loop */
    async retryFeed() {
        return await call("retry_feed");
    },
    async takeoverFeed() {
        return await call("takeover_feed");
    },
    async confirmFed() {
        return await call("confirm_fed");
    },
    async abandonFeed() {
        return await call("abandon_feed");
    },
    async retryPick() {
        return await call("retry_pick");
    },
    async takeoverPick() {
        return await call("takeover_pick");
    },
    async confirmPicked() {
        return await call("confirm_picked");
    },
    async abandonPick() {
        return await call("abandon_pick");
    },
    async moveToInitialPickPosition() {
        return await call("move_to_initial_pick_position");
    },
    async adjustPickPosition(position: Vec3) {
        return await call("adjust_pick_position", { position });
    },
    async enableVacuum() {
        return await call("enable_vacuum");
    },
    async disableVacuum() {
        return await call("disable_vacuum");
    },
    async discard() {
        return await call("discard");
    },
    async retryAlign() {
        return await call("retry_align");
    },
    async takeoverAlign() {
        return await call("takeover_align");
    },
    async confirmAligned() {
        return await call("confirm_aligned");
    },
    async abandonAlign() {
        return await call("abandon_align");
    },
    async adjustDetectionOptions(options: DetectionOptions) {
        return await call("adjust_detection_options", { options });
    },
    async adjustAlignment(position: Vec2, rotation: number) {
        return await call("adjust_alignment", { position, rotation });
    },
};
