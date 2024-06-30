/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, query, useStore } from "@glimmer/lit";
import { type BoardDefn } from "@glimmer/stores/project";
import { confirmUnsavedChanges, EditorController, getFormData } from "../base";
import styles from "./editor.styles";
import type { BoardsWorkbenchStore } from "./store";

import "./part-editor";
import "./part-list";

@element
export class GlBoardsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @useStore()
    store?: BoardsWorkbenchStore;

    private _editor = new EditorController(this, {
        getState: () => this.store?.editorGroup.getCurrentEditor(),
        setState: (state) => this.store?.editorGroup.updateCurrentEditor(state),
        close: async (state) => {
            await this.store?.editorGroup.closeEditor(state, confirmUnsavedChanges);
        },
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
                    <gl-boards-workbench-part-list .store=${this.store}></gl-boards-workbench-part-list>
                </div>
                <gl-button-group align="right">
                    <gl-button variant="secondary" @click=${this._editor.handleCancel}>Cancel</gl-button>
                    <gl-button type="submit" ?loading=${this._editor.pending}>Save</gl-button>
                </gl-button-group>
            </gl-stack>
        </form>`;
    }

    /* Part editor functionality */

    private _renderPartEditor() {
        const hasPartEditor = this.store?.getBoardPartEditor() !== null;

        if (!hasPartEditor) {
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
            .store=${this.store}></gl-boards-workbench-part-editor>`;
    }

    private _handleNewPartClick(e: MouseEvent) {
        this.store?.openBoardPartEditor();
    }

    /* Fiducial editor functionality */

    private _handleNewFiducialClick(e: MouseEvent) {
        // TODO
    }
}
