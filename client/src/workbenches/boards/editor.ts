/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { dotProperty, element, html, nothing, query, state } from "@glimmer/lit";
import { makeBoardPartDefn, projectStore, type BoardDefn, type BoardPartDefn } from "@glimmer/stores/project";
import type { IWorkbenchEditorState, WorkbenchItemActionEvent } from "../base";
import {
    confirmDelete,
    confirmUnsavedChanges,
    getFormData,
    WorkbenchEditorChangeEvent,
    WorkbenchEditorCloseEvent,
    WorkbenchEditorSubmitEvent,
} from "../base";
import styles from "./editor.styles";

import "./part-editor";
import "./part-list";

@element
export class GlBoardsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @dotProperty()
    state: IWorkbenchEditorState<BoardDefn> | null = null;

    @state()
    _partState: IWorkbenchEditorState<BoardPartDefn> | null = null;

    private _renderBoardEditor(board: BoardDefn) {
        return html`<form part="board-editor" @submit=${this._handleSubmit} @change=${this._handleChange}>
            <gl-stack>
                <gl-text-field name="name" label="Name" value=${board.name} required></gl-text-field>
                <gl-text-field name="description" label="Description" value=${board.description}></gl-text-field>
                <div>
                    <label>Part placements</label>
                    <gl-boards-workbench-part-list
                        .boardPartDefns=${board.part_defns}
                        @--workbench-item-action=${this._handlePartAction}></gl-boards-workbench-part-list>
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

        const data = getFormData(this._form);

        state.modified = true;
        state.valid = this._form.checkValidity();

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

    private _handlePartAction(e: WorkbenchItemActionEvent<BoardPartDefn>) {
        const { action, item } = e;

        if (!item) {
            return;
        }

        switch (action) {
            case "edit":
                return this._openPart(item);
            case "remove":
                return void this._maybeDeletePart(item);
            default:
                console.error(`Unknown action`, action);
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
