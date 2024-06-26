/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";
import { isString } from "@glimmer/common/types";
import { type EditorState, EditorStore } from "./editor";

export type EditorGroupState<T extends object> = {
    editors: Map<string, EditorStore<T>>;
    current: string | null;
};

export class EditorGroupStore<T extends object> extends Store<EditorGroupState<T>> {
    constructor(initialState?: Partial<EditorGroupState<T>>) {
        super({
            editors: new Map(),
            current: null,
            ...initialState,
        });
    }

    getCurrentEditor(): EditorStore<T> | null {
        const { current, editors } = this.state;
        if (!current) {
            return null;
        }
        return editors.get(current) ?? null;
    }

    setCurrentEditor(editorOrId: string | EditorStore<T> | null) {
        const id = isString(editorOrId) ? editorOrId : editorOrId?.state.id ?? null;
        this.state = { current: id };
    }

    getEditor(id: string): EditorStore<T> | null {
        return this.state.editors.get(id) ?? null;
    }

    addEditor(id: string, item: T, initial?: Partial<EditorState<T>>): EditorStore<T> {
        const { editors } = this.state;

        let editor = editors.get(id);

        if (!editor) {
            item = window.structuredClone(item);

            editor = new EditorStore({
                id: id,
                item: item,
                modified: false,
                valid: true,
                ...initial,
            });

            editor.onStateChange(() => this.notifyStateChange(new Set(["editors"])));

            editors.set(id, editor);
        }

        this.state = { editors, current: id };

        return editor;
    }

    removeEditor(editorOrId: string | EditorStore<T>) {
        let { current, editors } = this.state;

        const id = isString(editorOrId) ? editorOrId : editorOrId.state.id;
        const editor = editors.get(id);

        if (editor) {
            editor.dispose();
        }

        editors.delete(id);

        if (current === id) {
            current = null;
        }

        this.state = { editors, current };
    }
}
