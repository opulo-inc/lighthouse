/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { create } from "@glimmer/common/yrsa";
import { makeFiducialDefn, projectStore, type FiducialDefn, type ScriptDefn } from "@glimmer/stores/project";
import { createEditorGroupStore, createEditorStore, makeEditorForItem } from "../base/editors2";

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
    // TODO: temporary stuff until we get projectStore migrated to Yrsa, once done, we can just
    // use the project store directly in the workbench.
    projectStore.onStateChange(({ changedKeys }) => {
        if (changedKeys?.has("fiducial_defns")) {
            set({ fiducialDefns: { ...projectStore.state.fiducial_defns } });
        }
        if (changedKeys?.has("script_defns")) {
            set({ scriptDefns: { ...projectStore.state.script_defns } });
        }
    });

    return {
        fiducialDefns: {},
        scriptDefns: {},
        deleteFiducial: async (fiducial) => {
            await projectStore.removeItem(fiducial.ulid);
        },
        saveFiducial: async (fiducial) => {
            await wait(1000); // TODO: Remove, this is just for testing
            await projectStore.updateItem(fiducial);
            return true;
        },
    };
});
