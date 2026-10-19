/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create as _create } from "@glimmer/rpc/controller";

import type { Check, FiducialOptions, Vec2 } from "./schema";

export default function create(name: string) {
    const { store, isBusy, mutate, query } = _create<Check>(name, {
        state: "initial",
        position: null,
        initial_position: null,
        measured_position: null,
        options: {
            light_sensitivity: 0,
            diameter: 0,
            margin: 0,
        },
        result: null,
        is_optional: false,
        was_manual: false,
        is_done: false,
        outcome: "not_done",
    });

    return {
        store,
        isBusy,
        actions: {
            async get() {
                return await query<Check>("get");
            },
            async start() {
                return await mutate("start");
            },
            async moveToInitial() {
                return await mutate("move_to_initial");
            },
            async measure() {
                return await mutate("measure");
            },
            async adjustOptions(options: FiducialOptions) {
                return await mutate("adjust_options", { options });
            },
            async adjustPosition(position: Vec2) {
                return await mutate("adjust_position", { position });
            },
            async confirmMeasured() {
                return await mutate("confirm_measured");
            },
            async confirmManual() {
                return await mutate("confirm_manual");
            },
            async skip() {
                return await mutate("skip");
            },
        },
    };
}

export type Store = ReturnType<typeof create>;
