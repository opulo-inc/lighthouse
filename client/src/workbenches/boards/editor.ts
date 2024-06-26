/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, query, useStore } from "@glimmer/lit";
import { makeBoardPartDefn, projectStore, type BoardDefn, type BoardPartDefn } from "@glimmer/stores/project";
import {
    confirmDelete,
    EditorCloseEvent,
    EditorGroupController,
    EditorStore,
    EditorSubmitEvent,
    getFormData,
    type ItemActionEvent,
} from "../base";
import styles from "./editor.styles";

import "./part-editor";
import "./part-list";

@element
export class GlBoardsWorkbenchEditor extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @useStore()
    private store: EditorStore<BoardDefn> | null = null;

    /*
    The BoardDefn editor has has sub-editors for parts and fiducials. These are managed in the same way that the
    workbench manages tabbed editors, it's just limited to one editor at a time.
    */
    private _editors = new EditorGroupController<BoardPartDefn>(this, {
        id: (item) => item.ulid,
        tabName: (item) => item.reference,
    });

    private _renderBoardEditor(board: BoardDefn) {
        return html`<form part="board-editor" @submit=${this._handleSubmit} @change=${this._handleChange}>
            <gl-stack>
                <gl-text-field name="name" label="Name" value=${board.name} required></gl-text-field>
                <gl-text-field name="description" label="Description" value=${board.description}></gl-text-field>
                <div>
                    <label>Part placements</label>
                    <gl-boards-workbench-part-list
                        .store=${this.store}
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
        const store = this._editors.current;

        if (!store) {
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
            .store=${store}
            @--workbench-editor-submit=${this._handlePartEditorSubmit}
            @--workbench-editor-close=${this._handlePartEditorClose}></gl-boards-workbench-part-editor>`;
    }

    override render() {
        const item = this.store?.state.item || null;
        if (!item) {
            return;
        }

        const boardEditor = this._renderBoardEditor(item);
        const partEditor = this._renderPartEditor();

        return html`${boardEditor}
            <div class="divider"></div>
            ${partEditor}`;
    }

    close() {
        this.dispatchEvent(new EditorCloseEvent());
    }

    @query("form")
    private _form!: HTMLFormElement;

    private _updateState() {
        const { store } = this;
        if (!store) {
            return;
        }

        const valid = this._form.checkValidity();
        const data = getFormData(this._form);

        store.state = {
            modified: true,
            valid,
            item: { ...store.state.item, ...data },
        };
    }

    private _handleChange(e: Event) {
        this._updateState();
    }

    private async _handleSubmit(e: Event) {
        e.preventDefault();

        const { store } = this;
        if (!store) {
            return;
        }

        this._updateState();

        await projectStore.updateItem(store.state.item);

        store.state = { modified: false };

        this.close();
    }

    private _handleCancel(e: MouseEvent) {
        this.close();
    }

    /* Callbacks related to part / fiducial editing */

    private _handleNewPartClick(e: MouseEvent) {
        if (this._editors.current?.state.modified) {
            // TODO: prompt
            return;
        }

        this._editors.open(makeBoardPartDefn(), { valid: false, modified: true });
    }

    private _handleNewFiducialClick(e: MouseEvent) {
        // TODO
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
        if (this._editors.current?.state.modified) {
            // TODO: prompt
            return;
        }

        this._editors.open(part);
    }

    private get _partDefns(): Record<string, BoardPartDefn> | null {
        return this.store?.state.item.part_defns || null;
    }

    private async _maybeDeletePart(part: BoardPartDefn) {
        const { _partDefns } = this;
        if (!_partDefns) {
            return;
        }

        if (!(await confirmDelete(part.reference))) {
            return;
        }

        delete _partDefns[part.ulid];

        this._updateState();
    }

    private _handlePartEditorSubmit(e: EditorSubmitEvent) {
        e.stopPropagation();

        const { current } = this._editors;
        if (!current) {
            return;
        }
        const { valid, modified, item } = current.state;

        if (!valid || !modified) {
            return;
        }

        const { _partDefns } = this;
        if (!_partDefns) {
            return;
        }

        const oldData = _partDefns[item.ulid];
        _partDefns[item.ulid] = { ...oldData, ...item };

        this._updateState();
    }

    private _handlePartEditorClose(e: EditorCloseEvent) {
        e.stopPropagation();
        if (this._editors.state.current) {
            void this._editors.close(this._editors.state.current);
        }
    }
}
