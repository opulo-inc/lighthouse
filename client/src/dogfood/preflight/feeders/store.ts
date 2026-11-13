/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import type { Flow } from "./schema";
export type { Flow };

const { store, mutate, isBusy } = create<Flow>("preflight.feeders", {
    state: "initial",
    current_feeder: null,
    outcome: "not_done",
});

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },
    async startCheckingFeeder(feeder_name: string) {
        return await mutate("start_checking_feeder", { feeder_name });
    },
    async confirm() {
        return await mutate("confirm");
    },
};
