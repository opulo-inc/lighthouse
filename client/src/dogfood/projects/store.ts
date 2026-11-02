/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import { type ProjectsList } from "./schema";

const { store, query, mutate } = create<ProjectsList>("projects", {
    items: [],
});

export { store };

export const actions = {
    async list(): Promise<ProjectsList> {
        return await query<ProjectsList>("list");
    },
    async delete(name: string) {
        return await mutate("delete", { name });
    },
    async rename(name: string, new_name: string) {
        return await mutate("rename", { name, new_name });
    },
    async duplicate(name: string, new_name: string) {
        return await mutate("duplicate", { name, new_name });
    },
    async importToml(name: string, src: string) {
        return await mutate("import_toml", { name, src });
    },
    async exportToml(name: string): Promise<string> {
        return await mutate<string>("export_toml", { name });
    },
    async importPos(name: string, src: string) {
        return await mutate("import_pos", { name, src });
    },
};
