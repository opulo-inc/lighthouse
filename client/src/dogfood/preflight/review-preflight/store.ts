/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";
import type { ConfirmedBoard } from "../common/boards";
import type { ConfirmedFeederSummary } from "../common/feeders";

export type { ConfirmedBoard, ConfirmedFeederSummary };

export type ReviewPreflight = {
    feeders: Record<string, ConfirmedFeederSummary>;
    boards: Record<string, ConfirmedBoard>;
};

export type Store = ReviewPreflight & {
    busy: boolean;
    moveToPark: () => Promise<void>;
    moveHeadToFiducial: (boardName: string, fiducialName: string) => Promise<void>;
    moveNozzleToFiducial: (nozzle: string, boardName: string, fiducialName: string) => Promise<void>;
    moveNozzleToFeeder: (nozzle: string, feederName: string) => Promise<void>;
    confirm: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<ReviewPreflight>("review_preflight");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        feeders: {},
        boards: {},
        busy: false,
        moveToPark: async () => await run("move_to_park"),
        moveHeadToFiducial: async (boardName: string, fiducialName: string) =>
            await run("move_head_to_fiducial", { board_name: boardName, fiducial_name: fiducialName }),
        moveNozzleToFiducial: async (nozzle: string, boardName: string, fiducialName: string) =>
            await run("move_nozzle_to_fiducial", { nozzle, board_name: boardName, fiducial_name: fiducialName }),
        moveNozzleToFeeder: async (nozzle: string, feederName: string) =>
            await run("move_nozzle_to_feeder", { nozzle, feeder_name: feederName }),
        confirm: async () => await run("confirm"),
        cancel: async () => await run("cancel"),
    };
});
