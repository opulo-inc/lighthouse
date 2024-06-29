/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type EditorState } from "./editor";

export type EditorGroupPluginState<T extends object> = {
    editors: Map<string, EditorState<T>>;
    current: string | null;
};

export interface EditorGroupPluginActions<T extends object> {
    getState(): EditorGroupPluginState<T>;
    setState(state: EditorGroupPluginState<T>): void;
    createEditor(item?: T): EditorState<T>;
}

type OptionalId = string | null | undefined;

export class EditorGroupPlugin<T extends object> {
    constructor(public readonly actions: EditorGroupPluginActions<T>) {}

    get state(): EditorGroupPluginState<T> {
        return this.actions.getState();
    }
    set state(value: Partial<EditorGroupPluginState<T>>) {
        this.actions.setState({ ...this.state, ...value });
    }

    getCurrentEditor(): EditorState<T> | null {
        const { current, editors } = this.state;
        if (!current) {
            return null;
        }
        return editors.get(current) ?? null;
    }

    setCurrentEditor(id: OptionalId) {
        this.state = { current: id ?? null };
    }

    getEditor(id: OptionalId): EditorState<T> | null {
        if (!id) {
            return null;
        }
        return this.state.editors.get(id) ?? null;
    }

    addEditor(existingItem?: T): EditorState<T> {
        const { editors } = this.state;

        const newEditor = this.actions.createEditor(existingItem);
        let currentEditor = editors.get(newEditor.id);

        if (!currentEditor) {
            // Check if the new editor is also editing a *new* item, in which
            // case the defaults for valid and modified are changed.
            const isNewItem = newEditor.item !== existingItem;

            // Deeply clone the new editor's item, since we don't want to update
            // live values until the editor has been submitted, and it's possible
            // to pass in a reference to the live object here.
            const clonedItem = isNewItem ? newEditor.item : window.structuredClone(newEditor.item);

            currentEditor = {
                modified: isNewItem,
                valid: !isNewItem,
                pending: false,
                ...newEditor,
                item: clonedItem,
            };

            editors.set(currentEditor.id, currentEditor);
        }

        this.state = { editors, current: currentEditor.id };

        return newEditor;
    }

    removeEditor(id: OptionalId) {
        let { current, editors } = this.state;
        if (!id) {
            return;
        }

        editors.delete(id);

        if (current === id) {
            current = null;
        }

        this.state = { editors, current };
    }

    updateEditor(state: EditorState<T>) {
        const { editors } = this.state;
        const { id } = state;

        const current = editors.get(id);
        if (!current) {
            return;
        }

        editors.set(id, { ...current, ...state });

        this.state = { editors };
    }
}
