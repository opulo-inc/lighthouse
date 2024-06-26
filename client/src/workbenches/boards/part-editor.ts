/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { dotProperty, element, html, nothing, query } from "@glimmer/lit";
import { projectStore, type BoardPartDefn } from "@glimmer/stores/project";
import { EditorChangeEvent, EditorCloseEvent, EditorStore, EditorSubmitEvent, getFormData } from "../base";
import styles from "./part-editor.styles";

@element
export class GlBoardsWorkbenchPartEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @dotProperty()
    store: EditorStore<BoardPartDefn> | null = null;

    override render() {
        const { item } = this.store?.state ?? {};
        if (!item) {
            return nothing;
        }

        const parts = [...Object.values(projectStore.state.part_defns)];

        return html`<form id="part-form" @submit=${this._handleSubmit} @change=${this._handleChange}>
            <gl-stack>
                <gl-text-field name="reference" label="Reference" value=${item.reference} required></gl-text-field>
                <gl-text-field name="value" label="Value" value=${item.value}></gl-text-field>
                <gl-text-field name="package" label="Package" value=${item.package}></gl-text-field>
                <gl-combobox name="part" label="Part" value=${item.part ?? ""}>
                    ${parts.map((s) => html`<gl-menu-item value="${s.ulid}">${s.name}</gl-menu-item>`)}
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
                    <gl-button variant="secondary" @click=${this._handleCancel}>Cancel</gl-button>
                    <gl-button type="submit">Save</gl-button>
                </gl-button-group>
            </gl-stack>
        </form>`;
    }

    close() {
        this.dispatchEvent(new EditorCloseEvent());
    }

    @query("form")
    private _form!: HTMLFormElement;

    private _updateState() {
        const { store } = this;
        if (!store) {
            return;
        }

        const valid = this._form.checkValidity();
        const data = getFormData(this._form);

        // TODO: At some point this should be figured out more holistically, checkboxes/switches are a pain in HTML
        // forms, and we shouldn't special case this every time.
        data["do_not_place"] = data["do_not_place"] === "on";

        store.state = {
            modified: true,
            valid,
            item: { ...store.state.item, ...data },
        };

        this.dispatchEvent(new EditorChangeEvent(store.state));
    }

    private _handleChange(e: Event) {
        this._updateState();
    }

    private _handleSubmit(e: Event) {
        e.preventDefault();

        const { store } = this;
        if (!store) {
            return;
        }

        this._updateState();

        this.dispatchEvent(new EditorSubmitEvent(store.state));

        store.state = { modified: false };
        this.close();
    }

    private _handleCancel(e: MouseEvent) {
        this.close();
    }
}
