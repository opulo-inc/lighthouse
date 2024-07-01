/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { Store } from "@glimmer/common/store";
import {
    makeFiducialDefn,
    ProjectStore,
    projectStore,
    type FiducialDefn,
    type ScriptDefn,
} from "@glimmer/stores/project";
import { EditorGroupPlugin, type EditorState } from "../base";

export type FiducialEditorState = EditorState<FiducialDefn>;

interface FiducialsWorkbenchState {
    editors: Map<string, FiducialEditorState>;
    currentEditor: string | null;
}

export class FiducialsWorkbenchStore extends Store<FiducialsWorkbenchState> {
    public editorGroup: EditorGroupPlugin<FiducialEditorState>;

    constructor(
        public readonly projectStore: ProjectStore,
        initialState?: Partial<FiducialsWorkbenchState>,
    ) {
        super({
            editors: new Map(),
            currentEditor: null,
            ...initialState,
        });

        this.editorGroup = new EditorGroupPlugin({
            getState: () => {
                return {
                    editors: this.state.editors,
                    current: this.state.currentEditor,
                };
            },
            setState: (state) => {
                this.state = { editors: state.editors, currentEditor: state.current };
            },
            createEditor(item?: FiducialDefn) {
                item ??= makeFiducialDefn();
                return { id: item.ulid, item: item };
            },
        });

        this.attachStore(projectStore, { watchKeys: ["fiducial_defns", "script_defns"] });
    }

    getFiducials() {
        return this.projectStore.state.fiducial_defns;
    }

    getFiducial(ulid: string) {
        return this.getFiducials()[ulid] ?? null;
    }

    async removeFiducial(fiducial: FiducialDefn) {
        await this.projectStore.removeItem(fiducial.ulid);
    }

    async saveFiducial(fiducial: FiducialDefn) {
        await wait(1000); // TODO: Remove, this is just for testing
        await this.projectStore.updateItem(fiducial);
    }

    getFiducialScriptDefn(ulid: string | null) {
        return this.projectStore.resolve<ScriptDefn>(ulid);
    }
}

export const fiducialsWorkbenchStore = new FiducialsWorkbenchStore(projectStore);
