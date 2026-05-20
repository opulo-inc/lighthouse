/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

export type App = {
    mode: "idle" | "flight" | "preflight";
};

const { store, query, mutate } = create<App>("app", {
    mode: "idle",
});

export { store };

export const actions = {
    async get() {
        return await query<App>("get");
    },
    async reloadConfig() {
        return await mutate("reload_config");
    },
    async startPreflight() {
        return await mutate("start_preflight");
    },
    async restartFlight() {
        return await mutate("restart_flight");
    },
    async exitFlight() {
        return await mutate("exit_flight");
    },
    async internalDirectStartFlight() {
        return await mutate("internal_direct_start_flight");
    },
};
