/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import type { BoardFiducialDefn } from "@glimmer/stores/project";
import { EditorController } from "../base";
import { editorStore, fiducialEditorStore, workbenchStore } from "./store";

@element
export class GlBoardsWorkbenchFiducialEditor extends GlimmerElement {
    private _store = useStore(this, fiducialEditorStore);

    private _editor = new EditorController(this, fiducialEditorStore, {
        produceItem: (item: BoardFiducialDefn) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...item, ...data }, valid };
        },
        handleSave: (item: BoardFiducialDefn) => {
            editorStore.get().saveFiducial(item);
        },
    });

    private _fiducialDefns = useSelector(
        this,
        workbenchStore.select(({ fiducialDefns }) => fiducialDefns),
    );

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const { item, pending } = this._store.get();
        if (!item) {
            return nothing;
        }

        const fiducialDefns = [...Object.values(this._fiducialDefns.get())];

        return html`<form id="fiducial-form" ${this._editor.formEventHandlers()} ?inert=${pending}>
            <gl-stack>
                <gl-field label="Reference">
                    <gl-text-input name="reference" value=${item.reference} required></gl-text-input>
                </gl-field>
                <gl-field label="Value">
                    <gl-text-input name="value" value=${item.value}></gl-text-input>
                </gl-field>
                <gl-field label="Package">
                    <gl-text-input name="package" value=${item.package}></gl-text-input>
                </gl-field>
                <gl-field label="Fiducial">
                    <gl-combobox name="fiducial" value=${item.fiducial ?? ""}>
                        ${fiducialDefns.map((s) => html`<gl-menu-item value="${s.ulid}">${s.name}</gl-menu-item>`)}
                    </gl-combobox>
                </gl-field>
                <gl-field label="Location">
                    <label>X</label>
                    <gl-text-input
                        name="location.x"
                        type="number"
                        step="0.0001"
                        unit="mm"
                        required
                        value=${item.location.x}></gl-text-input>
                    <label>Y</label>
                    <gl-text-input
                        name="location.y"
                        type="number"
                        step="0.0001"
                        unit="mm"
                        required
                        value=${item.location.y}></gl-text-input>
                    <label>Rotation</label>
                    <gl-text-input
                        name="location.rotation"
                        type="number"
                        step="0.0001"
                        unit="°"
                        required
                        value=${item.location.rotation}></gl-text-input>
                </gl-field>
                <gl-field label="Side">
                    <gl-combobox name="location.side" required value=${item.location.side}>
                        <gl-menu-item value="front">Front</gl-menu-item>
                        <gl-menu-item value="back">Back</gl-menu-item>
                    </gl-combobox>
                </gl-field>
                <gl-button-group align="right">
                    ${this._editor.renderCancelButton()} ${this._editor.renderSaveButton()}
                </gl-button-group>
            </gl-stack>
        </form>`;
    }
}
