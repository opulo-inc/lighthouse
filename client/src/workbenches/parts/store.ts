/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import { Store } from "@glimmer/common/store";
import { makePartDefn, ProjectStore, projectStore, type PartDefn, type ScriptDefn } from "@glimmer/stores/project";
import { type EditorState } from "../base";
import { EditorGroupPlugin } from "../base/editor-group";

export type PartEditorState = EditorState<PartDefn>;

interface PartsWorkbenchState {
    editors: Map<string, PartEditorState>;
    currentEditor: string | null;
}

export class PartsWorkbenchStore extends Store<PartsWorkbenchState> {
    public editorGroup: EditorGroupPlugin<PartEditorState>;

    constructor(
        public readonly projectStore: ProjectStore,
        initialState?: Partial<PartsWorkbenchState>,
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
            createEditor(existingItem?: PartDefn) {
                const item = existingItem ?? makePartDefn();
                return { id: item.ulid, item: item };
            },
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
        await wait(1000); // TODO: Remove, this is just for testing
        await this.projectStore.updateItem(part);
    }

    getPartScriptDefn(ulid: string | null) {
        return this.projectStore.resolve<ScriptDefn>(ulid);
    }
}

export const partsWorkbenchStore = new PartsWorkbenchStore(projectStore);
