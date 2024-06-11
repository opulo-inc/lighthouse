/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { unflatten } from "@glimmer/base/object";
import { projectStore, type PartDefn } from "@glimmer/core/project";
import { dotProperty, element, html, query } from "@glimmer/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/combobox";
import "../../elements/layout";
import "../../elements/panel";
import "../../elements/text-field";
import styles from "./parts-workbench-editor.styles";

export interface PartDefnEditorState {
    part: PartDefn;
    valid: boolean;
    modified: boolean;
}

export class EditorCloseEvent extends Event {
    constructor() {
        super("--editor-close", { bubbles: true, composed: true });
    }
}
export class EditorChangeEvent extends Event {
    constructor() {
        super("--editor-change", { bubbles: true, composed: true });
    }
}

@element
export class GlPartsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @dotProperty()
    state: PartDefnEditorState | null = null;

    override render() {
        const { part } = this.state ?? {};
        if (!part) {
            return html`nothing`;
        }

        const visionScripts = [...Object.values(projectStore.state.script_defns)];

        return html`
            <gl-stack>
                <form @submit=${this._handleSubmit} @change=${this._handleChange}>
                    <gl-stack>
                        <gl-text-field name="name" label="Name" value=${part.name} required></gl-text-field>
                        <gl-text-field name="description" label="Description" value=${part.description}></gl-text-field>
                        <gl-text-field name="part_no" label="Part number" value=${part.part_no}></gl-text-field>
                        <gl-text-field name="package" label="Package" value=${part.package}></gl-text-field>
                        <gl-button-group>
                            <gl-text-field
                                name="dimensions.x"
                                label="Length"
                                type="number"
                                value=${part.dimensions.x}></gl-text-field>
                            <span>x</span>
                            <gl-text-field
                                name="dimensions.y"
                                label="Width"
                                type="number"
                                value=${part.dimensions.y}></gl-text-field>
                            <span>x</span>
                            <gl-text-field
                                name="dimensions.z"
                                label="Height"
                                type="number"
                                value=${part.dimensions.z}></gl-text-field>
                        </gl-button-group>
                        <gl-combobox name="bottom_vision_script" label="Vision" value=${part.bottom_vision_script}>
                            ${visionScripts.map((s) => html`<gl-menu-item value="${s.ulid}">${s.name}</gl-menu-item>`)}
                        </gl-combobox>
                        <gl-button-group align="right">
                            <gl-button variant="secondary" @click=${this._handleCancel}>Cancel</gl-button>
                            <gl-button type="submit">Save</gl-button>
                        </gl-button-group>
                    </gl-stack>
                </form>
                <gl-stack>
                    <gl-debug-show-object .object=${{ ...this.state }}></gl-debug-show-object>
                </gl-stack>
            </gl-stack>
        `;
    }

    @query("form")
    private _form!: HTMLFormElement;

    private _handleFormChange() {
        const state = this.state;

        if (!state) {
            return;
        }

        state.modified = true;
        state.valid = this._form.checkValidity();

        const data = getFormData(this._form);

        state.part = { ...(state.part ?? {}), ...data };

        this.requestUpdate();
        this.dispatchEvent(new EditorChangeEvent());
    }

    private async _handleSubmit(e: Event) {
        e.preventDefault();
        this._handleFormChange();

        if (!this.state) {
            return;
        }

        await projectStore.updateItem(this.state.part);
        this.state.modified = false;

        this.dispatchEvent(new EditorCloseEvent());
    }

    private _handleChange(e: Event) {
        this._handleFormChange();
    }

    private _handleCancel(e: MouseEvent) {
        this.dispatchEvent(new EditorCloseEvent());
    }
}

// TODO: Move this somewhere else
function getFormData(form: HTMLFormElement) {
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries()) as Record<string, unknown>;
    return unflatten(data);
}
