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
import tableStyles from "@glimmer/elements/table/table.styles";
import "@glimmer/elements/text-field";
import { dotProperty, element, html, nothing, query } from "@glimmer/lit";
import { projectStore, type BoardDefn, type PartDefn } from "@glimmer/stores/project";
import type { IWorkbenchEditorState } from "../workbench/controller";
import { WorkbenchEditorChangeEvent, WorkbenchEditorCloseEvent } from "../workbench/events";
import { getFormData } from "../workbench/helpers";
import styles from "./boards-workbench-editor.styles";

@element
export class GlBoardsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @dotProperty()
    state: IWorkbenchEditorState<BoardDefn> | null = null;

    private _renderTable(body: unknown) {
        return html`<table class="is-full-width">
            <colgroup>
                <col class="column-ref" />
                <col class="column-value" />
                <col class="column-package" />
                <col class="column-part" />
                <col class="column-location" />
                <col class="column-side" />
                <col class="column-do-not-place" />
            </colgroup>
            <thead>
                <tr>
                    <th>Ref</th>
                    <td>Value</td>
                    <td>Package</td>
                    <td>Part</td>
                    <td>Location</td>
                    <td>Side</td>
                    <td align="right">DNP</td>
                </tr>
            </thead>
            <tbody>
                ${body}
            </tbody>
        </table>`;
    }

    private _renderParts() {
        const { item: board } = this.state ?? {};

        if (!board) {
            return nothing;
        }

        const body = Object.values(board.part_defns).map((item, n) => {
            const partDefn = projectStore.resolve<PartDefn>(item.part);
            const partName = partDefn?.name ?? "None";
            const loc = item.location;
            return html`<tr>
                <td>${item.reference}</td>
                <td>${item.value}</td>
                <td>${item.package}</td>
                <td class="ref">${partName}</td>
                <td><code>${loc.x}, ${loc.y}, ${loc.rotation}°</code></td>
                <td>${loc.side}</td>
                <td align="right"><gl-icon>${item.do_not_place ? "check" : "check_indeterminate_small"}</gl-icon></td>
            </tr>`;
        });

        return this._renderTable(body);
    }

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
                    ${this._renderParts()}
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
