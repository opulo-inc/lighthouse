/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { makeScriptDefn, projectStore, selectDefnCollections, type ScriptDefn } from "@glimmer/stores/project";
import { createEditorGroupStore, createEditorStore, makeEditorForItem } from "../base";

export const makeScriptDefnEditor = makeEditorForItem((item) => item.ulid, makeScriptDefn);

export const editorStore = createEditorStore<ScriptDefn>();
export const editorGroupStore = createEditorGroupStore<ScriptDefn>(makeScriptDefnEditor, editorStore);

export type WorkbenchState = {
    scriptDefns: Record<string, ScriptDefn>;
};

export type WorkbenchActions = {
    deleteScript: (script: ScriptDefn) => Promise<void>;
    saveScript: (script: ScriptDefn) => Promise<boolean>;
};

export const workbenchStore = create<WorkbenchState & WorkbenchActions>(({ set }) => {
    // Note: shallow copies data from the project workbench here, avoiding the need to use the projectStore in this
    // workbench's components.
    selectDefnCollections.subscribe(({ script_defns }) => set({ scriptDefns: script_defns }));

    return {
        scriptDefns: {},
        deleteScript: async (script) => {
            await projectStore.get().removeItem(script.ulid);
        },
        saveScript: async (script) => {
            await projectStore.get().updateItem(script);
            return true;
        },
    };
});
