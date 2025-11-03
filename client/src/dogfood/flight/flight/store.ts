/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { createActivityStore, frameworkStore } from "@glimmer/dogfood/stores/framework";
import type { BoardSummary } from "../common/board-summary";
import type { Phase, PlacementSummary } from "../common/placement-summary";

export type Flight = {
    boards: Record<string, BoardSummary>;
    current_board_name: string | null;
    current_placement_name: string | null;
    state: FlightState;
    paused_reason: PausedReason | null;
    failed_pause_point: boolean;
    placement_pause_points: Record<string, boolean>;
    part_pause_points: Record<string, boolean>;
};

export type PausedReason = "step" | "failed" | "placement" | "part";
export type FlightState = "running" | "paused" | "stopped" | "completed";

export type Store = Flight & {
    busy: boolean;
    review: "feed" | "pick" | "align" | "place" | null;

    currentPlacement: () => PlacementSummary | null;
    placementCounts: () => { total: number; placed: number; cancelled: number; completed: number };

    pause: () => Promise<void>;
    resume: () => Promise<void>;
    stepOnce: () => Promise<void>;
    setFailedPausePoint: (enabled: boolean) => Promise<void>;
    setPlacementPausePoint: (
        board_name: string,
        placement_name: string,
        phase: Phase,
        enabled: boolean,
    ) => Promise<void>;
    setPartPausePoint: (part_name: string, phase: Phase, enabled: boolean) => Promise<void>;
    cancel: () => Promise<void>;
    skipBoard: (board_name: string) => Promise<void>;
    skipPlacement: (board_name: string, placement_name: string) => Promise<void>;
    returnToPreflight: () => Promise<void>;
    returnToSetup: () => Promise<void>;
};

export const store = create<Store>(({ get, set }) => {
    const activity = createActivityStore<Flight>("flight");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => set({ ...state, busy: !!running_action }));

    // TODO: I don't love how this is done, but it works for now.
    frameworkStore
        .select(({ current_activity }) => current_activity)
        .subscribe((current_activity) => {
            const activity_name = current_activity?.split("/").at(-1) ?? "";
            const review = ({
                review_feed: "feed",
                review_pick: "pick",
                review_align: "align",
                review_place: "place",
            }[activity_name] ?? null) as Store["review"];
            set({ review });
        });

    return {
        boards: {},
        current_board_name: null,
        current_placement_name: null,
        state: "paused",
        paused_reason: null,
        failed_pause_point: true,
        placement_pause_points: {},
        part_pause_points: {},

        busy: false,
        review: null,

        placementCounts: () => {
            const { boards } = get();
            let total = 0;
            let placed = 0;
            let cancelled = 0;

            for (const board of Object.values(boards)) {
                for (const placement of Object.values(board.placements)) {
                    total += 1;
                    switch (placement.state) {
                        case "placed":
                            placed += 1;
                            break;
                        case "cancelled":
                            cancelled += 1;
                            break;
                    }
                }
            }

            return { total, placed, cancelled, completed: placed + cancelled };
        },

        currentPlacement: () => {
            const { current_board_name, current_placement_name, boards } = get();
            if (!current_board_name || !current_placement_name) {
                return null;
            }
            return boards[current_board_name]?.placements[current_placement_name] ?? null;
        },

        pause: () => run("pause"),
        resume: () => run("resume"),
        stepOnce: () => run("step_once"),
        setFailedPausePoint: (enabled) => run("set_failed_pause_point", { enabled }),
        setPlacementPausePoint: (board_name, placement_name, phase, enabled) =>
            run("set_placement_pause_point", { board_name, placement_name, phase, enabled }),
        setPartPausePoint: (part_name, phase, enabled) => run("set_part_pause_point", { part_name, phase, enabled }),
        cancel: () => run("cancel"),
        skipBoard: (board_name) => run("skip_board", { board_name }),
        skipPlacement: (board_name, placement_name) => run("skip_placement", { board_name, placement_name }),
        returnToPreflight: async () => await run("return_to_preflight"),
        returnToSetup: async () => await run("return_to_setup"),
    };
});
