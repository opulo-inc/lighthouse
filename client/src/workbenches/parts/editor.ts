/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import { type PartDefn } from "@glimmer/stores/project";
import { EditorController } from "../base";
import styles from "./editor.styles";
import { editorStore, workbenchStore } from "./store";

@element
export class GlPartsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _scriptDefns = useSelector(
        this,
        workbenchStore.select(({ scriptDefns }) => scriptDefns),
    );

    private _store = useStore(this, editorStore);

    private _editor = new EditorController(this, editorStore, {
        produceItem: (item: PartDefn) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...item, ...data }, valid };
        },
        handleSave: async (item: PartDefn) => {
            await workbenchStore.get().savePart(item);
        },
    });

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const { item, pending } = this._store.get();
        if (!item) {
            return nothing;
        }

        const visionScripts = [...Object.values(this._scriptDefns.get())];

        return html`
            <form ${this._editor.formEventHandlers()} ?inert=${pending}>
                <gl-stack>
                    <gl-field label="Name">
                        <gl-text-input name="name" value=${item.name} required></gl-text-input>
                    </gl-field>
                    <gl-field label="Description">
                        <gl-text-input name="description" value=${item.description}></gl-text-input>
                    </gl-field>
                    <gl-field label="Part number">
                        <gl-text-input name="part_no" value=${item.part_no}></gl-text-input>
                    </gl-field>
                    <gl-field label="Package">
                        <gl-text-input name="package" value=${item.package}></gl-text-input>
                    </gl-field>
                    <gl-field label="Dimensions">
                        <label>X</label>
                        <gl-text-input
                            name="dimensions.x"
                            type="number"
                            step="0.001"
                            suffix="mm"
                            value=${item.dimensions.x}></gl-text-input>
                        <label>Y</label>
                        <gl-text-input
                            name="dimensions.y"
                            type="number"
                            step="0.001"
                            suffix="mm"
                            value=${item.dimensions.y}></gl-text-input>
                        <label>Z</label>
                        <gl-text-input
                            name="dimensions.z"
                            type="number"
                            step="0.001"
                            suffix="mm"
                            value=${item.dimensions.z}></gl-text-input>
                    </gl-field>
                    <gl-field label="Vision">
                        <gl-combobox name="bottom_vision_script" value=${item.bottom_vision_script ?? ""}>
                            ${visionScripts.map((s) => html`<gl-menu-item value="${s.ulid}">${s.name}</gl-menu-item>`)}
                        </gl-combobox>
                    </gl-field>
                    <gl-button-group align="right">
                        ${this._editor.renderCancelButton()} ${this._editor.renderSaveButton()}
                    </gl-button-group>
                </gl-stack>
            </form>
        `;
    }
}
