/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { createHostStore } from "./common";
import "./host";

export type App = {
    mode: "idle" | "flight" | "preflight";
};

const { store, call } = createHostStore<App>("app", {
    mode: "idle",
});

export { store };

export const actions = {
    async get() {
        return await call<App>("get");
    },
    async startPreflight() {
        return await call("start_preflight");
    },
    async startFlight() {
        return await call("start_flight");
    },
    async internalDirectStartFlight() {
        return await call("internal_direct_start_flight");
    },
};
