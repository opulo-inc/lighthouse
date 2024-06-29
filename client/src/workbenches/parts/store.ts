/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { Store } from "@glimmer/common/store";
import { makePartDefn, ProjectStore, projectStore, type PartDefn, type ScriptDefn } from "@glimmer/stores/project";
import { EditorGroupStore } from "../base";

interface PartsWorkbenchState {
    editorGroup: EditorGroupStore<PartDefn>;
}

export class PartsWorkbenchStore extends Store<PartsWorkbenchState> {
    constructor(
        public readonly projectStore: ProjectStore,
        initialState?: Partial<PartsWorkbenchState>,
    ) {
        super({
            editorGroup: new EditorGroupStore<PartDefn>({
                getItemId(item) {
                    return item.ulid;
                },
                saveItem: async (item) => {
                    return this.savePart(item);
                },
                createNewItem() {
                    return makePartDefn();
                },
            }),
            ...initialState,
        });

        this.attachStore(projectStore, { watchKeys: ["part_defns", "script_defns"] });
    }

    getParts() {
        return this.projectStore.state.part_defns;
    }

    getPart(ulid: string) {
        return this.getParts()[ulid] ?? null;
    }

    async removePart(part: PartDefn) {
        await this.projectStore.removeItem(part.ulid);
    }

    async savePart(part: PartDefn) {
        await wait(2000); // TODO: Remove, this is just for testing
        await this.projectStore.updateItem(part);
    }

    getPartScriptDefn(ulid: string | null) {
        return this.projectStore.resolve<ScriptDefn>(ulid);
    }
}

export const partsWorkbenchStore = new PartsWorkbenchStore(projectStore);
