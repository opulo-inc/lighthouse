/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type EditorState } from "./state";
import type { Prompter } from "./types";

interface EditorPluginActions<
    EditorStateType extends EditorState<ItemType>,
    ItemType extends object = EditorStateType["item"],
> {
    getState(): EditorStateType | null;
    setState(state: EditorStateType): void;
    clearState(): void;
    createEditor(item?: EditorStateType["item"] | null | undefined): EditorStateType;
}

export class EditorPlugin<
    EditorStateType extends EditorState<ItemType>,
    ItemType extends object = EditorStateType["item"],
> {
    constructor(public readonly actions: EditorPluginActions<EditorStateType>) {}

    get state(): EditorStateType | null {
        return this.actions.getState();
    }
    set state(value: EditorStateType) {
        this.actions.setState({ ...this.state, ...value });
    }

    get isOpen() {
        return this.state !== null;
    }
    get isModified() {
        return this.state?.modified ?? false;
    }

    open(item?: ItemType | null | undefined) {
        const newEditor = this.actions.createEditor(item);

        // Deeply clone the new editor's item, since we don't want to update
        // live values until the editor has been submitted, and it's possible
        // to pass in a reference to the live object here.
        const clonedItem = window.structuredClone(newEditor.item);

        this.state = {
            ...newEditor,
            pending: false,
            item: clonedItem,
        };
    }

    update(state: Partial<EditorStateType>) {
        if (!this.state) {
            return;
        }

        this.state = {
            ...this.state,
            ...state,
        };
    }

    close() {
        this.actions.clearState();
    }

    async openWithPrompt(item?: ItemType | null | undefined, prompter?: Prompter) {
        if (this.state?.modified && prompter) {
            if (!(await prompter())) {
                return false;
            }
        }
        this.open(item);
        return true;
    }

    async closeWithPrompt(prompter?: Prompter) {
        if (this.state?.modified && prompter) {
            if (!(await prompter())) {
                return false;
            }
        }
        this.close();
        return true;
    }
}
