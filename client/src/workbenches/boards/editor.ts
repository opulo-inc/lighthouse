/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import type { BoardDefn } from "@glimmer/stores/project";
import { EditorController } from "../base";
import styles from "./editor.styles";
import { editorStore, fiducialEditorStore, openSubEditorWithPrompt, partEditorStore, workbenchStore } from "./store";

import "./fiducial-editor";
import "./fiducial-list";
import "./part-editor";
import "./part-list";

@element
export class GlBoardsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    private _store = useStore(this, editorStore);

    private _editor = new EditorController(this, editorStore, {
        produceItem: (item: BoardDefn) => {
            const data = getFormData(this._form);
            const valid = this._form.checkValidity();
            return { item: { ...item, ...data }, valid };
        },
        handleSave: async (item: BoardDefn) => {
            await workbenchStore.get().saveBoard(item);
        },
    });

    private _isPartEditorOpen = useSelector(
        this,
        partEditorStore.select(({ isOpen }) => isOpen()),
    );
    private _isFiducialEditorOpen = useSelector(
        this,
        fiducialEditorStore.select(({ isOpen }) => isOpen()),
    );

    @query("form")
    private _form!: HTMLFormElement;

    override render() {
        const { item: board, pending } = this._store.get();
        if (!board) {
            return;
        }

        const boardEditor = this._renderBoardEditor(board, pending);

        const partEditor = this._renderPartEditor();
        const fiducialEditor = this._renderFiducialEditor();
        const sideEditor = partEditor ?? fiducialEditor ?? this._renderEmptySideEditor();

        return html`${boardEditor}
            <div class="divider"></div>
            ${sideEditor}`;
    }

    private _renderBoardEditor(board: BoardDefn, pending: boolean) {
        return html`<form part="board-editor" ${this._editor.formEventHandlers()} ?inert=${pending}>
            <gl-stack>
                <gl-field label="Name">
                    <gl-text-input name="name" value=${board.name} required></gl-text-input>
                </gl-field>
                <gl-field label="Description">
                    <gl-text-input name="description" value=${board.description}></gl-text-input>
                </gl-field>
                <div>
                    <label>Part placements</label>
                    <gl-boards-workbench-part-list></gl-boards-workbench-part-list>
                </div>
                <div>
                    <label>Fiducial locations</label>
                    <gl-boards-workbench-fiducial-list></gl-boards-workbench-fiducial-list>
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
        await openSubEditorWithPrompt("part", null);
    }

    private async _handleNewFiducialClick(e: MouseEvent) {
        await openSubEditorWithPrompt("fiducial", null);
    }

    private _renderPartEditor() {
        if (!this._isPartEditorOpen.get()) {
            return null;
        }
        return html`<gl-boards-workbench-part-editor part="side-editor"></gl-boards-workbench-part-editor>`;
    }
    private _renderFiducialEditor() {
        if (!this._isFiducialEditorOpen.get()) {
            return null;
        }
        return html`<gl-boards-workbench-fiducial-editor part="side-editor"></gl-boards-workbench-fiducial-editor>`;
    }
}
