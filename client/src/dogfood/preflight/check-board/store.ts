/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";
import {
    emptyBoard,
    emptyPendingBoard,
    emptyPosedBoard,
    type Board,
    type PendingBoard,
    type PosedBoard,
} from "../common/boards";

export { emptyBoard, emptyPendingBoard, emptyPosedBoard };
export type { Board, PendingBoard, PosedBoard };

export type CheckBoardState = "initial" | "pending" | "posed" | "skipped" | "confirmed";
export type CheckBoard = {
    state: CheckBoardState;
    initial: Board;
    pending: PendingBoard;
    posed: PosedBoard | null;
};

export type Store = CheckBoard & {
    busy: boolean;
    start: () => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckBoard>("check_board");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        state: "initial",
        initial: emptyBoard(),
        pending: emptyPendingBoard(),
        posed: null,

        busy: false,

        start: async () => await run("start"),
        confirm: async () => await run("confirm"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
