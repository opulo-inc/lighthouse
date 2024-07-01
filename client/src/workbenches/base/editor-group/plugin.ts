/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type EditorState } from "../editor/state";
import type { Prompter } from "../editor/types";

export type EditorGroupPluginState<EditorStateType extends EditorState<any>> = {
    editors: Map<string, EditorStateType>;
    current: string | null;
};

export interface EditorGroupPluginActions<EditorStateType extends EditorState<object>, ItemType> {
    getState(): EditorGroupPluginState<EditorStateType>;
    setState(state: EditorGroupPluginState<EditorStateType>): void;
    createEditor(item?: ItemType | null | undefined): EditorStateType;
}

type OptionalId = string | null | undefined;

export class EditorGroupPlugin<
    EditorStateType extends EditorState<ItemType>,
    ItemType extends object = EditorStateType["item"],
> {
    constructor(public readonly actions: EditorGroupPluginActions<EditorStateType, ItemType>) {}

    get state(): EditorGroupPluginState<EditorStateType> {
        return this.actions.getState();
    }
    set state(value: Partial<EditorGroupPluginState<EditorStateType>>) {
        this.actions.setState({ ...this.state, ...value });
    }

    get currentEditorId(): OptionalId {
        return this.state.current;
    }
    set currentEditorId(value: OptionalId) {
        this.state = { current: value ?? null };
    }

    get currentEditor(): EditorStateType | null {
        const { current, editors } = this.state;
        if (!current) {
            return null;
        }
        return editors.get(current) ?? null;
    }
    set currentEditor(state: Partial<EditorStateType>) {
        const current = this.currentEditor;
        if (!current) {
            return;
        }
        this.updateEditor({ id: current.id, ...state });
    }

    getEditor(id: OptionalId): EditorStateType | null {
        if (!id) {
            return null;
        }
        return this.state.editors.get(id) ?? null;
    }

    addEditor(existingItem?: ItemType): EditorStateType {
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

    updateEditor(state: Partial<EditorStateType> & { id: string }) {
        const { editors } = this.state;
        const { id } = state;

        const current = editors.get(id);
        if (!current) {
            return;
        }

        editors.set(id, { ...current, ...state });

        this.state = { editors };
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

    async closeEditorWithPrompt(state: EditorStateType, prompter?: Prompter): Promise<boolean> {
        if (state.modified && prompter) {
            if (!(await prompter())) {
                return false;
            }
        }
        this.removeEditor(state.id);
        return true;
    }
}
