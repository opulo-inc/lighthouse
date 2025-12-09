/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { createActivityStore } from "../../stores/framework";
import { emptyJoggerXYZ, type JoggerXYZ } from "../common/jogger";
import { type CheckFeeder, type State } from "./schema";

export type CheckFeederActivity = {
    feeder: CheckFeeder;
    jogger: JoggerXYZ;
};

export type Store = State & {
    busy: boolean;
};

const activityStore = createActivityStore<CheckFeeder>("check_feeder");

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
            part: "",
            nozzle: "",
            pick_position: [0, 0, 0],
            feed_distance_mm: 0,
            rotation_in_tape: 0,
            photon_address: null,
            is_present: false,
            is_confirmed: false,
            is_optional: false,
        },
        jogger: emptyJoggerXYZ(),
        busy: false,
    };
});

export const actions = {
    async checkPresence(): Promise<void> {
        return await activityStore.get().run("check_presence");
    },
    async checkPickPosition(): Promise<void> {
        return await activityStore.get().run("check_pick_position");
    },
    async adjustPickPosition(position: Vec3): Promise<void> {
        return await activityStore.get().run("adjust_pick_position", { position });
    },
    async confirmPickPosition(): Promise<void> {
        return await activityStore.get().run("confirm_pick_position");
    },
    async skip(): Promise<void> {
        return await activityStore.get().run("skip");
    },
    async cancel(): Promise<void> {
        return await activityStore.get().run("cancel");
    },
};
