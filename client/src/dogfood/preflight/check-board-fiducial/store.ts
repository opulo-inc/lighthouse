/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { type Vec2 } from "@glimmer/dogfood/common/geometry";
import { createActivityStore } from "../../stores/framework";
import { emptyBoard, type Board } from "../common/boards";
import { emptyFiducial, type Fiducial, type MeasureFiducialOptions, type PendingFiducial } from "../common/fiducials";
import { emptyJoggerXY, type JoggerXY } from "../common/jogger";
import type { MeasureResult } from "../common/measurement";

export type { Fiducial };

export type CheckBoardFiducialState = "initial" | "preparing" | "pending" | "measuring" | "measured" | "confirmed";

export type CheckBoardFiducial = {
    state: CheckBoardFiducialState;
    initial: Fiducial;
    pending: PendingFiducial;
    result: MeasureResult | null;
    jogger: JoggerXY;
    board: Board;
};

export type Store = CheckBoardFiducial & {
    busy: boolean;
    lastActionWasMeasure: boolean;
    prepare: () => Promise<void>;
    measure: () => Promise<void>;
    adjustOptions: (options: MeasureFiducialOptions) => Promise<void>;
    adjustPosition: (xy: Vec2) => Promise<void>;
    confirm: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckBoardFiducial>("check_board_fiducial");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action, completed_action } }) => {
        set({
            ...state,
            busy: !!running_action,
            // TODO: This is used only to determine when to show the vision result in the camera preview. Eventually,
            // we should have a service on the host that can notify the client when a new vision image is published
            // to handle this in a more elegant way.
            lastActionWasMeasure: completed_action?.name == "measure",
        });
    });

    const initial = emptyFiducial();

    return {
        state: "initial",
        initial: initial,
        pending: { initial: initial, position: initial.position, options: initial.options },
        result: null,
        jogger: emptyJoggerXY(),
        board: emptyBoard(),

        busy: false,
        lastActionWasMeasure: false,

        prepare: async () => await run("prepare"),
        measure: async () => await run("measure"),
        adjustOptions: async (options) => await run("adjust_options", { options }),
        adjustPosition: async (xy: Vec2) => await run("adjust_position", { xy }),
        confirm: async () => await run("confirm"),
        cancel: async () => await run("cancel"),
    };
});
