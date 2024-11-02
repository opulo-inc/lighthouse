/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import type { ScriptDefn } from "@glimmer/stores/project";
import { EditorController } from "../base";
import styles from "./editor.styles";
import { editorStore, workbenchStore } from "./store";

@element
export class GlScriptsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _store = useStore(this, editorStore);

    private _editor = new EditorController(this, editorStore, {
        produceItem: (item: ScriptDefn) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...item, ...data }, valid };
        },
        handleSave: async (item: ScriptDefn) => {
            await workbenchStore.get().saveScript(item);
        },
    });

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const { item, pending } = this._store.get();
        if (!item) {
            return nothing;
        }

        return html`
            <form ${this._editor.formEventHandlers()} ?inert=${pending}>
                <gl-stack>
                    <gl-field label="Name">
                        <gl-text-input name="name" value=${item.name} required></gl-text-input>
                    </gl-field>
                    <gl-field label="Code">
                        <gl-text-input name="code" value=${item.code}></gl-text-input>
                    </gl-field>
                    <gl-button-group align="right">
                        ${this._editor.renderCancelButton()} ${this._editor.renderSaveButton()}
                    </gl-button-group>
                </gl-stack>
            </form>
        `;
    }
}
