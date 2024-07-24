/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import {
    makeFiducialDefn,
    projectStore,
    selectDefnCollections,
    type FiducialDefn,
    type ScriptDefn,
} from "@glimmer/stores/project";
import { createEditorGroupStore, createEditorStore, makeEditorForItem } from "../base";

export const makeFiducialDefnEditor = makeEditorForItem((item) => item.ulid, makeFiducialDefn);

export const editorStore = createEditorStore<FiducialDefn>();
export const editorGroupStore = createEditorGroupStore<FiducialDefn>(makeFiducialDefnEditor, editorStore);

export type WorkbenchState = {
    fiducialDefns: Record<string, FiducialDefn>;
    scriptDefns: Record<string, ScriptDefn>;
};

export type WorkbenchActions = {
    deleteFiducial: (fiducial: FiducialDefn) => Promise<void>;
    saveFiducial: (fiducial: FiducialDefn) => Promise<boolean>;
};

export const workbenchStore = create<WorkbenchState & WorkbenchActions>(({ set }) => {
    // Note: shallow copies data from the project workbench here, avoiding the need to use the projectStore in this
    // workbench's components.
    selectDefnCollections.subscribe(({ fiducial_defns, script_defns }) =>
        set({ fiducialDefns: fiducial_defns, scriptDefns: script_defns }),
    );

    return {
        fiducialDefns: {},
        scriptDefns: {},
        deleteFiducial: async (fiducial) => {
            await projectStore.get().removeItem(fiducial.ulid);
        },
        saveFiducial: async (fiducial) => {
            await projectStore.get().updateItem(fiducial);
            return true;
        },
    };
});
