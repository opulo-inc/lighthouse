/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { createActivityStore } from "../../stores/framework";
import type { Board, PendingBoards } from "../common/boards";
import { emptyBoard, emptyPendingBoards } from "../common/boards";

export { emptyBoard, emptyPendingBoards };
export type { Board, PendingBoards };

export type CheckBoardsState = "initial" | "checking" | "skipped" | "completed";
export type CheckBoards = {
    state: CheckBoardsState;
    pending: PendingBoards;
};

export type Store = CheckBoards & {
    busy: boolean;
    start: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckBoards>("check_boards");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        state: "initial",
        pending: emptyPendingBoards(),
        busy: false,
        start: async () => await run("start"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
