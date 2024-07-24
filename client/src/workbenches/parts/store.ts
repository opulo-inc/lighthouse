/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import {
    makePartDefn,
    projectStore,
    selectDefnCollections,
    type PartDefn,
    type ScriptDefn,
} from "@glimmer/stores/project";
import { createEditorGroupStore, createEditorStore, makeEditorForItem } from "../base";

export const makePartDefnEditor = makeEditorForItem((item) => item.ulid, makePartDefn);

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
    // Note: shallow copies data from the project workbench here, avoiding the need to use the projectStore in this
    // workbench's components.
    selectDefnCollections.subscribe(({ part_defns, script_defns }) =>
        set({ partDefns: part_defns, scriptDefns: script_defns }),
    );

    return {
        partDefns: {},
        scriptDefns: {},
        deletePart: async (part) => {
            await projectStore.get().removeItem(part.ulid);
        },
        savePart: async (part) => {
            await projectStore.get().updateItem(part);
            return true;
        },
    };
});
