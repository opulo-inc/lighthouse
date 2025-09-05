/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import { type Vec2 } from "@glimmer/dogfood/common/geometry";
import { createActivityStore } from "../../stores/framework";
import { emptyBoard, type Board } from "../check-board/store";
import { emptyJoggerXY, type JoggerXY } from "../common/jogger";
import {
    emptyFiducial,
    type Fiducial,
    type FiducialMeasureOptions,
    type FiducialMeasureResult,
} from "../common/measure-fiducial-workflow";
import type { MeasureWorkflowState } from "../common/measure-workflow";

export type { Fiducial, FiducialMeasureOptions, FiducialMeasureResult, MeasureWorkflowState };

export type CheckBoardFiducial = {
    state: MeasureWorkflowState;
    pending: Fiducial;
    result: FiducialMeasureResult | null;
    jogger: JoggerXY;
    board: Board;
};

export type Store = CheckBoardFiducial & {
    busy: boolean;
    lastActionWasMeasure: boolean;
    prepare: () => Promise<void>;
    measure: () => Promise<void>;
    adjustOptions: (options: FiducialMeasureOptions) => Promise<void>;
    adjustPosition: (xy: Vec2) => Promise<void>;
    confirm: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckBoardFiducial>("check_board_fiducial");
    const { run } = activity.get();

    activity.subscribe(({ state, running_action, completed_action }) => {
        set({
            ...state,
            busy: !!running_action,
            // TODO: This is used only to determine when to show the vision result in the camera preview. Eventually,
            // we should have a service on the host that can notify the client when a new vision image is published
            // to handle this in a more elegant way.
            lastActionWasMeasure: completed_action?.name == "measure",
        });
    });

    return {
        state: "initial",
        pending: emptyFiducial(),
        result: null,
        jogger: emptyJoggerXY(),
        board: emptyBoard(),

        busy: false,
        lastActionWasMeasure: false,

        prepare: async () => await run("prepare"),
        measure: async () => await run("measure"),
        adjustOptions: async (options: FiducialMeasureOptions) => await run("adjust_options", { options }),
        adjustPosition: async (xy: Vec2) => await run("adjust_position", { xy }),
        confirm: async () => await run("confirm"),
        cancel: async () => await run("cancel"),
    };
});
