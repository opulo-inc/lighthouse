/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { create } from "@glimmer/common/yrsa";
import { makePartDefn, projectStore, type PartDefn, type ScriptDefn } from "@glimmer/stores/project";
import { createEditorGroupStore, createEditorStore, type EditorState } from "../base/editors2";

export function makePartDefnEditor(part?: PartDefn | null): EditorState<PartDefn> {
    const partOrNewPart = part ?? makePartDefn();
    return {
        id: partOrNewPart.ulid,
        item: window.structuredClone(partOrNewPart),
        valid: true,
        modified: !(partOrNewPart === part),
        pending: false,
    };
}

export const editorStore = createEditorStore<PartDefn>();
export const editorGroupStore = createEditorGroupStore<PartDefn>(makePartDefnEditor, editorStore);

export type WorkbenchState = {
    partDefns: Record<string, PartDefn>;
    scriptDefns: Record<string, ScriptDefn>;
};

export type WorkbenchActions = {
    deletePart: (part: PartDefn) => Promise<void>;
    savePart: (part: PartDefn) => Promise<boolean>;
};

export const workbenchStore = create<WorkbenchState & WorkbenchActions>(({ set }) => {
    // TODO: temporary stuff until we get projectStore migrated to Yrsa, once done, we can just
    // use the project store directly in the workbench.
    projectStore.onStateChange(({ changedKeys }) => {
        if (changedKeys?.has("part_defns")) {
            set({ partDefns: { ...projectStore.state.part_defns } });
        }
        if (changedKeys?.has("script_defns")) {
            set({ scriptDefns: { ...projectStore.state.script_defns } });
        }
    });

    return {
        partDefns: {},
        scriptDefns: {},
        deletePart: async (part) => {
            await projectStore.removeItem(part.ulid);
        },
        savePart: async (part) => {
            await wait(1000); // TODO: Remove, this is just for testing
            await projectStore.updateItem(part);
            return true;
        },
    };
});
