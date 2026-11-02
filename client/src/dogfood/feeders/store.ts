/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import { type Feeder, type FeedersList } from "./schema";

export type { Feeder };

const { store, query } = create<FeedersList>("feeders", {
    feeders: [],
});

export { store };

export const actions = {
    async list() {
        return await query<FeedersList>("list");
    },
    async setEnabled(feeder_name: string, enabled: boolean) {
        return await query("set_enabled", { feeder_name, enabled });
    },
};
