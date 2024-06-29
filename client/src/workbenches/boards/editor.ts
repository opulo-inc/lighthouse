/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { dotProperty, element, html, query, useStore } from "@glimmer/lit";
import { makeBoardPartDefn, type BoardDefn, type BoardPartDefn } from "@glimmer/stores/project";
import {
    confirmDelete,
    EditorCloseEvent,
    EditorController,
    getFormData,
    type EditorState,
    type ItemActionEvent,
} from "../base";
import styles from "./editor.styles";
import type { BoardEditorState, BoardsWorkbenchStore } from "./store";

import "./part-editor";
import "./part-list";

@element
export class GlBoardsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @useStore()
    store?: BoardsWorkbenchStore;

    @dotProperty()
    editorId?: string;

    get state(): BoardEditorState | null {
        return this.store?.editorGroup.getEditor(this.editorId) ?? null;
    }
    set state(value: Partial<BoardEditorState>) {
        const { state } = this;
        if (!state) {
            return;
        }
        this.store?.editorGroup.updateEditor({ ...state, ...value });
    }

    private _editor = new EditorController(this, {
        getState: () => this.state,
        setState: (value) => (this.state = value),
        updateState: (state) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...state.item, ...data }, valid };
        },
        save: async (state) => {
            await this.store?.saveBoard(state.item);
        },
    });

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const board = this._editor.item;
        if (!board) {
            return;
        }

        const boardEditor = this._renderBoardEditor(board);
        const partEditor = this._renderPartEditor();

        return html`${boardEditor}
            <div class="divider"></div>
            ${partEditor}`;
    }

    private _renderBoardEditor(board: BoardDefn) {
        return html`<form part="board-editor" ${this._editor.formEventHandlers()} ?inert=${this._editor.pending}>
            <gl-stack>
                <gl-text-field name="name" label="Name" value=${board.name} required></gl-text-field>
                <gl-text-field name="description" label="Description" value=${board.description}></gl-text-field>
                <div>
                    <label>Part placements</label>
                    <gl-boards-workbench-part-list
                        .store=${this.store}
                        .parts=${board.part_defns}
                        @--workbench-item-action=${this._handlePartAction}></gl-boards-workbench-part-list>
                </div>
                <gl-button-group align="right">
                    <gl-button variant="secondary" @click=${this._editor.handleCancel}>Cancel</gl-button>
                    <gl-button type="submit" ?loading=${this._editor.pending}>Save</gl-button>
                </gl-button-group>
            </gl-stack>
        </form>`;
    }
    /* Part editor functionality */

    private get _partDefns(): Record<string, BoardPartDefn> | null {
        return this._editor.item?.part_defns ?? null;
    }
    private set _partDefns(value: Record<string, BoardPartDefn>) {
        const current = this._partDefns;
        if (!current) {
            return;
        }
        this._editor.item = { part_defns: { ...current, ...value } };
    }
    private get _partEditor(): EditorState<BoardPartDefn> | null {
        return this.state?.partEditor ?? null;
    }
    private set _partEditor(newState: EditorState<BoardPartDefn> | null) {
        this.state = { partEditor: newState };
    }

    private _renderPartEditor() {
        const state = this._partEditor;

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
            .store=${this.store}
            .state=${state}
            .save=${this._handlePartEditorSave}
            @--workbench-editor-close=${this._handlePartEditorClose}></gl-boards-workbench-part-editor>`;
    }

    private _handlePartAction(e: ItemActionEvent<BoardPartDefn>) {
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
        if (this._partEditor?.modified) {
            // TODO: prompt
            return;
        }

        this._partEditor = { id: part.ulid, item: part, modified: false, valid: true, pending: false };
    }

    private async _maybeDeletePart(part: BoardPartDefn) {
        if (!(await confirmDelete(part.reference))) {
            return;
        }

        const parts = this._partDefns ?? {};

        delete parts[part.ulid];

        this._partDefns = parts;
        this.state = { modified: true };
    }

    private _handleNewPartClick(e: MouseEvent) {
        this._openPart(makeBoardPartDefn());
    }

    private _handlePartEditorSave = (item: BoardPartDefn) => {
        const parts = this._partDefns ?? {};
        parts[item.ulid] = item;
        this._partDefns = parts;
        this.state = { modified: true };
    };

    private _handlePartEditorClose(e: EditorCloseEvent) {
        e.stopPropagation();
        this._partEditor = null;
    }

    /* Fiducial editor functionality */

    private _handleNewFiducialClick(e: MouseEvent) {
        // TODO
    }
}
