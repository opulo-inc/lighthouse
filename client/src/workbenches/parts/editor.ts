/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { dotProperty, element, html, nothing, query, useStore } from "@glimmer/lit";
import { projectStore } from "@glimmer/stores/project";
import { EditorController } from "../base";
import { confirmUnsavedChanges, getFormData } from "../base/helpers";
import styles from "./editor.styles";
import type { PartsWorkbenchStore } from "./store";

@element
export class GlPartsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    store?: PartsWorkbenchStore;

    @dotProperty()
    editorId?: string;

    private _editor = new EditorController(this, {
        getState: () => {
            return this.store?.editorGroup.getEditor(this.editorId);
        },
        setState: (editor) => {
            this.store?.editorGroup.updateEditor(editor);
        },
        close: async (state) => {
            await this.store?.editorGroup.closeEditor(state, confirmUnsavedChanges);
        },
        updateState: (state) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...state.item, ...data }, valid };
        },
        save: async (state) => {
            await this.store?.savePart(state.item);
        },
    });

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const part = this._editor.item;
        if (!part) {
            return nothing;
        }

        const visionScripts = [...Object.values(projectStore.state.script_defns)];

        return html`
            <form ${this._editor.formEventHandlers()} ?inert=${this._editor.pending}>
                <gl-stack>
                    <gl-text-field name="name" label="Name" value=${part.name} required></gl-text-field>
                    <gl-text-field name="description" label="Description" value=${part.description}></gl-text-field>
                    <gl-text-field name="part_no" label="Part number" value=${part.part_no}></gl-text-field>
                    <gl-text-field name="package" label="Package" value=${part.package}></gl-text-field>
                    <gl-field-group>
                        <gl-text-field
                            name="dimensions.x"
                            label="Length"
                            type="number"
                            step="0.001"
                            suffix="mm"
                            value=${part.dimensions.x}></gl-text-field>
                        <span>x</span>
                        <gl-text-field
                            name="dimensions.y"
                            label="Width"
                            type="number"
                            step="0.001"
                            suffix="mm"
                            value=${part.dimensions.y}></gl-text-field>
                        <span>x</span>
                        <gl-text-field
                            name="dimensions.z"
                            label="Height"
                            type="number"
                            step="0.001"
                            suffix="mm"
                            value=${part.dimensions.z}></gl-text-field>
                    </gl-field-group>
                    <gl-combobox name="bottom_vision_script" label="Vision" value=${part.bottom_vision_script ?? ""}>
                        ${visionScripts.map((s) => html`<gl-menu-item value="${s.ulid}">${s.name}</gl-menu-item>`)}
                    </gl-combobox>
                    <gl-button-group align="right">
                        <gl-button variant="secondary" @click=${this._editor.handleCancel}>Cancel</gl-button>
                        <gl-button type="submit" ?loading=${this._editor.pending}>Save</gl-button>
                    </gl-button-group>
                </gl-stack>
            </form>
        `;
    }
}
