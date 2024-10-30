/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, query } from "@glimmer/lit";
import type { BoardPartDefn } from "@glimmer/stores/project";
import { EditorController, getFormData } from "../base";
import { editorStore, partEditorStore, workbenchStore } from "./store";

@element
export class GlBoardsWorkbenchPartEditor extends GlimmerElement {
    private _store = useStore(this, partEditorStore);

    private _editor = new EditorController(this, partEditorStore, {
        produceItem: (item: BoardPartDefn) => {
            const data: Record<string, FormDataEntryValue | boolean> = getFormData(this._form);
            const valid = this._form.checkValidity();

            // TODO: At some point this should be figured out more holistically, checkboxes/switches are a pain in HTML
            // forms, and we shouldn't special case this every time.
            data["do_not_place"] = data["do_not_place"] === "on";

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
                <gl-text-field name="reference" label="Reference" value=${item.reference} required></gl-text-field>
                <gl-text-field name="value" label="Value" value=${item.value}></gl-text-field>
                <gl-text-field name="package" label="Package" value=${item.package}></gl-text-field>
                <gl-combobox name="part" label="Part" value=${item.part ?? ""}>
                    ${partDefns.map((s) => html`<gl-menu-item value="${s.ulid}">${s.name}</gl-menu-item>`)}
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
                <gl-switch name="do_not_place" label="Do not place" ?checked=${item.do_not_place}></gl-switch>
                <gl-button-group align="right">
                    ${this._editor.renderCancelButton()} ${this._editor.renderSaveButton()}
                </gl-button-group>
            </gl-stack>
        </form>`;
    }
}
