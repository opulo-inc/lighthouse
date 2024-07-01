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

import "./fiducial-editor";
import "./fiducial-list";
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
        const fiducialEditor = this._renderFiducialEditor();
        const sideEditor = partEditor ?? fiducialEditor ?? this._renderEmptySideEditor();

        return html`${boardEditor}
            <div class="divider"></div>
            ${sideEditor}`;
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
                <div>
                    <label>Fiducial locations</label>
                    <gl-boards-workbench-fiducial-list .store=${this.store}></gl-boards-workbench-fiducial-list>
                </div>
                <gl-button-group align="right">
                    ${this._editor.renderCancelButton()} ${this._editor.renderSaveButton()}
                </gl-button-group>
            </gl-stack>
        </form>`;
    }

    private _renderEmptySideEditor() {
        return html`<gl-center part="side-editor" class="empty">
            <p>Select a part or fiducial to edit,<br />or create a new one.</p>
            <gl-button-group>
                <gl-button quiet variant="secondary" icon="add" @click=${this._handleNewFiducialClick}>
                    New fiducial
                </gl-button>
                <gl-button quiet icon="add" @click=${this._handleNewPartClick}>New part</gl-button>
            </gl-button-group>
        </gl-center>`;
    }

    private async _handleNewPartClick(e: MouseEvent) {
        await this.store?.openBoardSideEditor("part", null, confirmUnsavedChanges);
    }

    private async _handleNewFiducialClick(e: MouseEvent) {
        await this.store?.openBoardSideEditor("fiducial", null, confirmUnsavedChanges);
    }

    private _renderPartEditor() {
        if (!this.store?.boardPartEditor.isOpen) {
            return null;
        }

        return html`<gl-boards-workbench-part-editor
            part="side-editor"
            .store=${this.store}></gl-boards-workbench-part-editor>`;
    }
    private _renderFiducialEditor() {
        if (!this.store?.boardFiducialEditor.isOpen) {
            return null;
        }

        return html`<gl-boards-workbench-fiducial-editor
            part="side-editor"
            .store=${this.store}></gl-boards-workbench-fiducial-editor>`;
    }
}
