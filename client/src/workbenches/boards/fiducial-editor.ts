/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, query, useStore } from "@glimmer/lit";
import { confirmUnsavedChanges, EditorController, getFormData } from "../base";
import styles from "./fiducial-editor.styles";
import type { BoardsWorkbenchStore } from "./store";

@element
export class GlBoardsWorkbenchFiducialEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    store?: BoardsWorkbenchStore;

    private _editor = new EditorController(this, {
        getState: () => {
            return this.store?.boardFiducialEditor.state;
        },
        setState: (state) => {
            this.store?.boardFiducialEditor.update(state);
        },
        close: async () => {
            await this.store?.boardFiducialEditor.closeWithPrompt(confirmUnsavedChanges);
        },
        updateState: (state) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...state.item, ...data }, valid };
        },
        save: (state) => {
            this.store?.saveBoardFiducial(state.item);
        },
    });

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const item = this._editor.item;
        if (!item) {
            return nothing;
        }

        const fiducials = [...Object.values(this.store?.getProjectFiducialDefns() ?? {})];

        return html`<form id="fiducial-form" ${this._editor.formEventHandlers()} ?inert=${this._editor.pending}>
            <gl-stack>
                <gl-text-field name="reference" label="Reference" value=${item.reference} required></gl-text-field>
                <gl-text-field name="value" label="Value" value=${item.value}></gl-text-field>
                <gl-text-field name="package" label="Package" value=${item.package}></gl-text-field>
                <gl-combobox name="fiducial" label="Fiducial" value=${item.fiducial ?? ""}>
                    ${fiducials.map((s) => html`<gl-menu-item value="${s.ulid}">${s.name}</gl-menu-item>`)}
                </gl-combobox>
                <gl-field-group>
                    <gl-text-field
                        name="location.x"
                        label="X"
                        type="number"
                        step="0.0001"
                        unit="mm"
                        required
                        value=${item.location.x}></gl-text-field>
                    <span>x</span>
                    <gl-text-field
                        name="location.y"
                        label="Y"
                        type="number"
                        step="0.0001"
                        unit="mm"
                        required
                        value=${item.location.y}></gl-text-field>
                    <span>x</span>
                    <gl-text-field
                        name="location.rotation"
                        label="Rotation"
                        type="number"
                        step="0.0001"
                        unit="°"
                        required
                        value=${item.location.rotation}></gl-text-field>
                </gl-field-group>
                <gl-combobox name="location.side" label="Side" required value=${item.location.side}>
                    <gl-menu-item value="front">Front</gl-menu-item>
                    <gl-menu-item value="back">Back</gl-menu-item>
                </gl-combobox>
                <gl-button-group align="right">
                    ${this._editor.renderCancelButton()} ${this._editor.renderSaveButton()}
                </gl-button-group>
            </gl-stack>
        </form>`;
    }
}
