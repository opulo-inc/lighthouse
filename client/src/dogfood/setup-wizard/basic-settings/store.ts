/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import { computed } from "@glimmer/common/yrsa";
import * as settingsStore from "../../settings/store";
import type { Check } from "./schema";

const {
    store,
    query,
    mutate,
    isBusy: stepIsBusy,
} = create<Check>("setup_wizard.basic_settings", {
    state: "initial",
    previous_settings: null,
    versions: [],
    is_done: false,
    outcome: "not_done",
});

export { store };

export const selectors = {
    settings: settingsStore.store.leaves.settings,
    result: settingsStore.store.leaves.apply_result,
    isBusy: computed([stepIsBusy, settingsStore.isBusy], ([a, b]) => a || b),
};

export const actions = {
    async get() {
        return await query<Check>("get");
    },
    async selectVersion(version: string | null) {
        await mutate("select_version", { version });
    },
    async confirm() {
        await mutate("confirm");
    },
};
