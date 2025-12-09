/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec2 } from "@glimmer/dogfood/common/geometry";

import { createActivityStore } from "../../stores/framework";
import { emptyJoggerXY } from "../common/jogger";

import type { State } from "./schema";
import { type MeasureFiducialOptions } from "./schema";

export type Store = State & {
    busy: boolean;
};

const activityStore = createActivityStore<State>("check_fiducial");

export const store = create<Store>(({ set }) => {
    activityStore.subscribe(({ state, meta: { running_action } }) => {
        set({
            ...state,
            busy: !!running_action,
        });
    });

    return {
        check: {
            state: "initial",
            name: "",
            board_name: "",
            board_position: [0, 0],
            initial_position: null,
            position: null,
            options: {
                light_sensitivity: 0,
                diameter: 0,
                margin: 0,
            },
            result: null,
            is_optional: false,
            was_skipped: false,
            was_manual: false,
        },
        jogger: emptyJoggerXY(),
        busy: false,
    };
});

export const actions = {
    async prepare(): Promise<void> {
        return await activityStore.get().run("prepare");
    },

    async moveToStart(): Promise<void> {
        return await activityStore.get().run("move_to_start");
    },

    async measure(): Promise<void> {
        return await activityStore.get().run("measure");
    },

    async adjustOptions(options: MeasureFiducialOptions): Promise<void> {
        return await activityStore.get().run("adjust_options", { options });
    },

    async adjustPosition(position: Vec2): Promise<void> {
        return await activityStore.get().run("adjust_position", { position });
    },

    async confirmMeasured(): Promise<void> {
        return await activityStore.get().run("confirm_measured");
    },

    async confirmManual(): Promise<void> {
        return await activityStore.get().run("confirm_manual");
    },

    async skip(): Promise<void> {
        return await activityStore.get().run("skip");
    },

    async cancel(): Promise<void> {
        return await activityStore.get().run("cancel");
    },
};
