/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import type { Check } from "./schema";

const { store, query, mutate, isBusy } = create<Check>("setup_wizard.camera_connection", {
    state: "initial",
    top_device: null,
    bottom_device: null,
    top_status: null,
    bottom_status: null,
    is_done: false,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async get() {
        return await query<Check>("get");
    },
    async find() {
        await mutate("find");
    },
    async connect(top_device: string | null, bottom_device: string | null) {
        await mutate("connect", { top_device, bottom_device });
    },
    async confirm() {
        await mutate("confirm");
    },
};
