/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import { type ConfigUpdates, type StripFeeder, type StripFeedersMap } from "./schema";

export type { StripFeeder };

const { store, mutate } = create<StripFeedersMap>("feeders.strip", {
    feeders: {},
});

export { store };

export const actions = {
    async add(feeder_name: string) {
        return await mutate<StripFeeder>("add", { feeder_name });
    },
    async remove(feeder_name: string) {
        return await mutate("remove", { feeder_name });
    },
    async setConfig(feeder_name: string, updates: Partial<ConfigUpdates>) {
        await mutate("set_config", { feeder_name, updates });
    },
    async setEnabled(feeder_name: string, enabled: boolean) {
        return await actions.setConfig(feeder_name, { is_enabled: enabled });
    },
    async confirm(feeder_name: string) {
        await mutate("confirm", { feeder_name });
    },
    async feed(feeder_name: string, require_ready: boolean = true) {
        await mutate("feed", { feeder_name, require_ready });
    },
};
