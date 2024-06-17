/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/combobox";
import "@glimmer/elements/field-group";
import "@glimmer/elements/layout";
import "@glimmer/elements/panel";
import "@glimmer/elements/text-field";
import { dotProperty, element, html, nothing, query } from "@glimmer/lit";
import { projectStore, type BoardDefn } from "@glimmer/stores/project";
import type { IWorkbenchEditorState } from "../workbench/controller";
import { WorkbenchEditorChangeEvent, WorkbenchEditorCloseEvent } from "../workbench/events";
import { getFormData } from "../workbench/helpers";
import styles from "./boards-workbench-editor.styles";

@element
export class GlBoardsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @dotProperty()
    state: IWorkbenchEditorState<BoardDefn> | null = null;

    override render() {
        const { item: board } = this.state ?? {};
        if (!board) {
            return nothing;
        }

        return html`
            <form @submit=${this._handleSubmit} @change=${this._handleChange}>
                <gl-stack>
                    <gl-text-field name="name" label="Name" value=${board.name} required></gl-text-field>
                    <gl-text-field name="description" label="Description" value=${board.description}></gl-text-field>
                    <gl-button-group align="right">
                        <gl-button variant="secondary" @click=${this._handleCancel}>Cancel</gl-button>
                        <gl-button type="submit">Save</gl-button>
                    </gl-button-group>
                </gl-stack>
            </form>
        `;
    }

    close() {
        this.dispatchEvent(new WorkbenchEditorCloseEvent());
    }

    @query("form")
    private _form!: HTMLFormElement;

    private _updateState() {
        const state = this.state;

        if (!state) {
            return;
        }

        state.modified = true;
        state.valid = this._form.checkValidity();

        const data = getFormData(this._form);

        state.item = { ...(state.item ?? {}), ...data };

        this.requestUpdate();
        this.dispatchEvent(new WorkbenchEditorChangeEvent());
    }

    private _handleChange(e: Event) {
        this._updateState();
    }

    private async _handleSubmit(e: Event) {
        e.preventDefault();
        this._updateState();

        if (!this.state) {
            return;
        }

        await projectStore.updateItem(this.state.item);
        this.state.modified = false;

        this.close();
    }

    private _handleCancel(e: MouseEvent) {
        this.close();
    }
}
