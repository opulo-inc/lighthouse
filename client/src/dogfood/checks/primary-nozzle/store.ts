/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create as _create } from "@glimmer/rpc/controller";

import type { Check, Vec3 } from "./schema";

export default function create(name: string) {
    const { store, mutate, isBusy } = _create<Check>(name, {
        state: "initial",
        name: "",
        reference_position: [0, 0, 0],
        initial_offset: [0, 0, 0],
        initial_position: [0, 0, 0],
        position: [0, 0, 0],
        offset: [0, 0, 0],
        is_done: false,
        outcome: "not_done",
    });

    return {
        store,
        isBusy,
        actions: {
            async start() {
                return await mutate("start");
            },
            async moveToReference() {
                return await mutate("move_to_reference");
            },
            async adjustPosition(position: Vec3) {
                return await mutate("adjust_position", { position });
            },
            async confirm() {
                return await mutate("confirm");
            },
            async skip() {
                return await mutate("skip");
            },
        },
    };
}

export type Store = ReturnType<typeof create>;
