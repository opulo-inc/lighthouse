/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, query, useStore } from "@glimmer/lit";
import { confirmUnsavedChanges, EditorController, getFormData } from "../base";
import styles from "./editor.styles";
import { scriptsWorkbenchStore } from "./store";

@element
export class GlScriptsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    store = scriptsWorkbenchStore;

    private _editor = new EditorController(this, {
        getState: () => {
            return this.store.editorGroup.currentEditor;
        },
        setState: (editor) => {
            this.store.editorGroup.updateEditor(editor);
        },
        close: async (state) => {
            await this.store.editorGroup.closeEditorWithPrompt(state, confirmUnsavedChanges);
        },
        updateState: (state) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...state.item, ...data }, valid };
        },
        save: async (state) => {
            await this.store.saveScript(state.item);
        },
    });

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const part = this._editor.item;
        if (!part) {
            return nothing;
        }

        return html`
            <form ${this._editor.formEventHandlers()} ?inert=${this._editor.pending}>
                <gl-stack>
                    <gl-text-field name="name" label="Name" value=${part.name} required></gl-text-field>
                    <gl-text-field name="code" label="Code" value=${part.code}></gl-text-field>
                    <gl-button-group align="right">
                        ${this._editor.renderCancelButton()} ${this._editor.renderSaveButton()}
                    </gl-button-group>
                </gl-stack>
            </form>
        `;
    }
}
