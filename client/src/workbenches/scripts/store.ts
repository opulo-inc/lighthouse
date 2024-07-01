/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { Store } from "@glimmer/common/store";
import { makeScriptDefn, ProjectStore, projectStore, type ScriptDefn } from "@glimmer/stores/project";
import { EditorGroupPlugin, type EditorState } from "../base";

export type ScriptEditorState = EditorState<ScriptDefn>;

interface ScriptsWorkbenchState {
    editors: Map<string, ScriptEditorState>;
    currentEditor: string | null;
}

export class ScriptsWorkbenchStore extends Store<ScriptsWorkbenchState> {
    public editorGroup: EditorGroupPlugin<ScriptEditorState>;

    constructor(
        public readonly projectStore: ProjectStore,
        initialState?: Partial<ScriptsWorkbenchState>,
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
            createEditor(item?: ScriptDefn) {
                item ??= makeScriptDefn();
                return { id: item.ulid, item: item };
            },
        });

        this.attachStore(projectStore, { watchKeys: ["script_defns"] });
    }

    getScripts() {
        return this.projectStore.state.script_defns;
    }

    getScript(ulid: string) {
        return this.getScripts()[ulid] ?? null;
    }

    async removeScript(script: ScriptDefn) {
        await this.projectStore.removeItem(script.ulid);
    }

    async saveScript(script: ScriptDefn) {
        await wait(1000); // TODO: Remove, this is just for testing
        await this.projectStore.updateItem(script);
    }
}

export const scriptsWorkbenchStore = new ScriptsWorkbenchStore(projectStore);
