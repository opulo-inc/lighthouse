/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { makeScriptDefn, projectStore, type ScriptDefn } from "@glimmer/stores/project";
import { createEditorGroupStore, createEditorStore, makeEditorForItem } from "../base/editors2";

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
    // TODO: temporary stuff until we get projectStore migrated to Yrsa, once done, we can just
    // use the project store directly in the workbench.
    projectStore.onStateChange(({ changedKeys }) => {
        if (changedKeys?.has("script_defns")) {
            set({ scriptDefns: { ...projectStore.state.script_defns } });
        }
    });

    return {
        scriptDefns: {},
        deleteScript: async (script) => {
            await projectStore.removeItem(script.ulid);
        },
        saveScript: async (script) => {
            await projectStore.updateItem(script);
            return true;
        },
    };
});
