/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { GlButton } from "@glimmer/elements/button";
import "@glimmer/elements/combobox";
import "@glimmer/elements/field-group";
import "@glimmer/elements/layout";
import "@glimmer/elements/panel";
import tableStyles from "@glimmer/elements/table/table.styles";
import "@glimmer/elements/text-field";
import { dotProperty, element, html, nothing, query, state } from "@glimmer/lit";
import {
    makeBoardPartDefn,
    projectStore,
    type BoardDefn,
    type BoardPartDefn,
    type PartDefn,
} from "@glimmer/stores/project";
import type { IWorkbenchEditorState } from "../workbench/controller";
import { WorkbenchEditorChangeEvent, WorkbenchEditorCloseEvent, WorkbenchEditorSubmitEvent } from "../workbench/events";
import { confirmDelete, confirmUnsavedChanges, getFormData } from "../workbench/helpers";
import styles from "./boards-workbench-editor.styles";
import "./boards-workbench-part-editor";

@element
export class GlBoardsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @dotProperty()
    state: IWorkbenchEditorState<BoardDefn> | null = null;

    @state()
    _partState: IWorkbenchEditorState<BoardPartDefn> | null = null;

    private _renderTable(body: unknown) {
        return html`<table class="is-full-width" @click=${this._handlePartTableClick}>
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
                    <td align="center">DNP</td>
                    <td></td>
                </tr>
            </thead>
            <tbody>
                ${body}
            </tbody>
        </table>`;
    }

    private _renderPartsTable(part_defns: Record<string, BoardPartDefn>) {
        const body = Object.values(part_defns).map((item, n) => {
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
                <td align="center"><gl-icon>${item.do_not_place ? "check" : "check_indeterminate_small"}</gl-icon></td>
                <td align="right">
                    <gl-button-group spacing="2">
                        <gl-button name="edit" data-item-ulid=${item.ulid} action icon="edit"></gl-button>
                        <gl-button
                            name="remove"
                            data-item-ulid=${item.ulid}
                            action
                            variant="danger"
                            icon="delete"></gl-button>
                    </gl-button-group>
                </td>
            </tr>`;
        });

        return this._renderTable(body);
    }

    private _renderBoardEditor(board: BoardDefn) {
        const partsTable = this._renderPartsTable(board.part_defns);

        return html`<form part="board-editor" @submit=${this._handleSubmit} @change=${this._handleChange}>
            <gl-stack>
                <gl-text-field name="name" label="Name" value=${board.name} required></gl-text-field>
                <gl-text-field name="description" label="Description" value=${board.description}></gl-text-field>
                <div>
                    <label>Part placements</label>
                    ${partsTable}
                </div>
                <gl-button-group align="right">
                    <gl-button variant="secondary" @click=${this._handleCancel}>Cancel</gl-button>
                    <gl-button type="submit">Save</gl-button>
                </gl-button-group>
            </gl-stack>
        </form>`;
    }

    private _renderPartEditor() {
        const state = this._partState;

        if (!state) {
            return html`<gl-center part="part-editor" class="part-editor-empty">
                <p>Select a part or fiducial to edit,<br />or create a new one.</p>
                <gl-button-group>
                    <gl-button quiet variant="secondary" icon="add" @click=${this._handleNewFiducialClick}>
                        New fiducial
                    </gl-button>
                    <gl-button quiet icon="add" @click=${this._handleNewPartClick}>New part</gl-button>
                </gl-button-group>
            </gl-center>`;
        }

        return html`<gl-boards-workbench-part-editor
            part="part-editor"
            .state=${state}
            @--workbench-editor-submit=${this._handlePartEditorSubmit}
            @--workbench-editor-close=${this._handlePartEditorClose}></gl-boards-workbench-part-editor>`;
    }

    override render() {
        const { item: board } = this.state ?? {};
        if (!board) {
            return nothing;
        }

        const boardEditor = this._renderBoardEditor(board);
        const partEditor = this._renderPartEditor();

        return html`${boardEditor}
            <div class="divider"></div>
            ${partEditor}`;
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

    private async _handleCancel(e: MouseEvent) {
        if (this.state?.modified && !(await confirmUnsavedChanges())) {
            return;
        }
        this.close();
    }

    /* Callbacks related to part editing */

    private _handleNewPartClick(e: MouseEvent) {
        this._partState = { item: makeBoardPartDefn(), valid: false, modified: true };
    }

    private _handleNewFiducialClick(e: MouseEvent) {
        // TODO
    }

    private _handlePartTableClick(e: MouseEvent) {
        const target = e.composedPath().find((e) => {
            return e instanceof GlButton;
        }) as GlButton | null;

        const ulid = target?.dataset?.["itemUlid"];

        if (!ulid) {
            return;
        }

        const action = target.name;
        const part = this.state?.item.part_defns[ulid];

        if (!part) {
            return;
        }

        if (action == "edit") {
            this._openPart(part);
        } else if (action == "remove") {
            void this._maybeDeletePart(part);
        }
    }

    private _openPart(part: BoardPartDefn) {
        this._partState = {
            modified: false,
            valid: true,
            item: { ...part },
        };
    }

    private async _maybeDeletePart(part: BoardPartDefn) {
        const partDefns = this.state?.item.part_defns;

        if (!partDefns) {
            return;
        }

        if (!(await confirmDelete(part.reference))) {
            return;
        }

        delete partDefns[part.ulid];

        this._updateState();
    }

    private _handlePartEditorSubmit(e: WorkbenchEditorSubmitEvent) {
        e.stopPropagation();

        const { valid, item: newData, modified } = this._partState ?? {};
        if (!valid || !newData || !modified) {
            return;
        }

        const partDefns = this.state?.item.part_defns;
        const currentData = partDefns?.[newData.ulid];

        if (!partDefns) {
            return;
        }

        partDefns[newData.ulid] = { ...currentData, ...newData };

        this._updateState();
    }

    private _handlePartEditorClose(e: WorkbenchEditorCloseEvent) {
        e.stopPropagation();
        this._partState = null;
    }
}
