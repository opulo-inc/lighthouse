/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import type { BoardPartDefn } from "@glimmer/stores/project";
import { EditorController } from "../base";
import { editorStore, partEditorStore, workbenchStore } from "./store";

@element
export class GlBoardsWorkbenchPartEditor extends GlimmerElement {
    private _store = useStore(this, partEditorStore);

    private _editor = new EditorController(this, partEditorStore, {
        produceItem: (item: BoardPartDefn) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...item, ...data }, valid };
        },
        handleSave: (item: BoardPartDefn) => {
            editorStore.get().savePart(item);
        },
    });

    private _partDefns = useSelector(
        this,
        workbenchStore.select(({ partDefns }) => partDefns),
    );

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const { item, pending } = this._store.get();
        if (!item) {
            return nothing;
        }

        const partDefns = [...Object.values(this._partDefns.get())];

        return html`<form id="part-form" ${this._editor.formEventHandlers()} ?inert=${pending}>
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
                <gl-field label="Part">
                    <gl-combobox name="part" value=${item.part ?? ""}>
                        ${partDefns.map((s) => html`<gl-menu-item value="${s.ulid}">${s.name}</gl-menu-item>`)}
                    </gl-combobox>
                </gl-field>
                <gl-field label="Location">
                    <label>X</label>
                    <gl-text-input
                        name="location.x"
                        label="X"
                        type="number"
                        step="0.0001"
                        unit="mm"
                        required
                        value=${item.location.x}></gl-text-input>
                    <label>Y</label>
                    <gl-text-input
                        name="location.y"
                        label="Y"
                        type="number"
                        step="0.0001"
                        unit="mm"
                        required
                        value=${item.location.y}></gl-text-input>
                    <label>Rotation</label>
                    <gl-text-input
                        name="location.rotation"
                        label="Rotation"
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
                <gl-field label="Do not place">
                    <gl-switch name="do_not_place" ?checked=${item.do_not_place}></gl-switch>
                </gl-field>
                <gl-button-group align="right">
                    ${this._editor.renderCancelButton()} ${this._editor.renderSaveButton()}
                </gl-button-group>
            </gl-stack>
        </form>`;
    }
}
