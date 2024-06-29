/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";
import { isString } from "@glimmer/common/types";
import { type EditorState, EditorStore, type EditorStoreActions } from "./editor";

export type EditorGroupState<T extends object> = {
    editors: Map<string, EditorStore<T>>;
    current: string | null;
};

export interface EditorGroupStoreActions<T> extends EditorStoreActions<T> {
    getItemId(item: T): string;
    createNewItem(): T;
}

export class EditorGroupStore<T extends object> extends Store<EditorGroupState<T>> {
    constructor(
        public readonly actions: EditorGroupStoreActions<T>,
        initialState?: Partial<EditorGroupState<T>>,
    ) {
        super({
            editors: new Map(),
            current: null,
            ...initialState,
        });
    }

    private _ensureId(value: string | T | EditorStore<T> | null | undefined): string | null {
        if (value === undefined || value === null) {
            return null;
        }
        if (isString(value)) {
            return value;
        }
        if (value instanceof Store) {
            return this.actions.getItemId(value.state.item);
        }
        return this.actions.getItemId(value);
    }

    getCurrentEditor(): EditorStore<T> | null {
        const { current, editors } = this.state;
        if (!current) {
            return null;
        }
        return editors.get(current) ?? null;
    }

    setCurrentEditor(editorOrId: string | EditorStore<T> | null) {
        const id = this._ensureId(editorOrId);
        this.state = { current: id };
    }

    getEditor(idOrItem: T | string): EditorStore<T> | null {
        const id = this._ensureId(idOrItem);
        if (!id) {
            return null;
        }

        return this.state.editors.get(id) ?? null;
    }

    addNewEditor(): EditorStore<T> {
        const item = this.actions.createNewItem();
        return this.addEditor(item, { modified: true, valid: false });
    }

    addEditor(item: T, initial?: Partial<EditorState<T>>): EditorStore<T> {
        const { editors } = this.state;

        const id = this.actions.getItemId(item);
        let editor = editors.get(id);

        if (!editor) {
            item = window.structuredClone(item);

            editor = new EditorStore(this.actions, {
                id: id,
                item: item,
                modified: false,
                valid: true,
                ...initial,
            });

            this.attachStore(editor, { notifyKeys: ["editors"] });

            editors.set(id, editor);
        }

        this.state = { editors, current: id };

        return editor;
    }

    removeEditor(editorOrId: string | EditorStore<T>) {
        let { current, editors } = this.state;

        const id = this._ensureId(editorOrId);
        if (!id) {
            return;
        }

        const editor = editors.get(id);

        if (editor) {
            editor.dispose();
            this.detachStore(editor);
        }

        editors.delete(id);

        if (current === id) {
            current = null;
        }

        this.state = { editors, current };
    }
}
