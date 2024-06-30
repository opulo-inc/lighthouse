/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { dotProperty, element, html, nothing, query, useStore } from "@glimmer/lit";
import { type BoardPartDefn } from "@glimmer/stores/project";
import { EditorController, getFormData, type EditorState } from "../base";
import styles from "./part-editor.styles";
import type { BoardsWorkbenchStore } from "./store";

@element
export class GlBoardsWorkbenchPartEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    store?: BoardsWorkbenchStore;

    @dotProperty()
    state?: EditorState<BoardPartDefn>;

    @dotProperty()
    save!: (part: BoardPartDefn) => void;

    @dotProperty()
    close!: (state: EditorState<BoardPartDefn>) => Promise<void>;

    private _editor = new EditorController(this, {
        getState: () => {
            return this.state;
        },
        setState: (state) => {
            this.state = Object.assign(this.state ?? {}, state);
        },
        close: async (state) => {
            await this.close(state);
        },
        updateState: (state) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();

            // TODO: At some point this should be figured out more holistically, checkboxes/switches are a pain in HTML
            // forms, and we shouldn't special case this every time.
            data["do_not_place"] = data["do_not_place"] === "on";

            return { item: { ...state.item, ...data }, valid };
        },
        save: (state) => {
            this.save(state.item);
        },
    });

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const item = this.state?.item;
        if (!item) {
            return nothing;
        }

        const parts = [...Object.values(this.store?.getPartDefns() ?? {})];

        return html`<form id="part-form" ${this._editor.formEventHandlers()} ?inert=${this._editor.pending}>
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
                    <gl-button variant="secondary" @click=${this._editor.handleCancel}>Cancel</gl-button>
                    <gl-button type="submit" ?loading=${this._editor.pending}>Save</gl-button>
                </gl-button-group>
            </gl-stack>
        </form>`;
    }
}
