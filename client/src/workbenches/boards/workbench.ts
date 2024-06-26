/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { makeBoardDefn, projectStore, type BoardDefn } from "@glimmer/stores/project";
import {
    confirmDelete,
    EditorGroupController,
    type EditorState,
    type IEditorGroupCallbacks,
    type ItemActionEvent,
    type TitleButtonClickEvent,
} from "../base";
import styles from "./workbench.styles";

import "./editor";
import "./list";

@element
export class GlBoardsWorkbench extends GlimmerElement implements IEditorGroupCallbacks<BoardDefn> {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    private _project = projectStore;

    private _editors = new EditorGroupController<BoardDefn>(this, {
        id: (item) => item.ulid,
        tabName: (item) => item.name,
    });

    private _renderItemEditor() {
        const { current } = this._editors;

        if (!current) {
            return null;
        }

        return html`<gl-boards-workbench-editor .store=${current}></gl-boards-workbench-editor>`;
    }

    override render() {
        if (!this._project) {
            return nothing;
        }

        const tabs = this._editors.renderTabs();
        const boardsList = html`<gl-boards-workbench-list
            @--workbench-item-action=${this._handleItemAction}></gl-boards-workbench-list>`;
        const boardEditor = this._renderItemEditor();

        const activeView = boardEditor ?? boardsList;

        return html`<gl-workbench-header @--title-button-click=${this._handleWorkbenchTitleClick}>
                <div slot="title">Boards</div>
                ${tabs}
                <gl-button slot="actions" quiet trailing-icon="add" @click=${this._handleNewClick}>New</gl-button>
            </gl-workbench-header>
            <main>${activeView}</main>`;
    }

    /* Workbench callbacks */

    async editorSubmittedCallback({ item }: EditorState<BoardDefn>) {
        await projectStore.updateItem(item);
    }

    /* Event handlers */

    private _handleWorkbenchTitleClick(e: TitleButtonClickEvent) {
        this._editors.deselect();
    }

    private async _handleItemAction({ item, action }: ItemActionEvent<BoardDefn>) {
        if (!item) {
            return;
        }

        if (action == "edit") {
            return this._editors.open(item);
        } else if (action == "remove") {
            return this._maybeRemoveItem(item);
        }
    }

    private _handleNewClick() {
        this._editors.open(makeBoardDefn(), { valid: false, modified: true });
    }

    /* Private state mutators */

    private async _maybeRemoveItem(item: BoardDefn | null) {
        if (!item) {
            return;
        }

        if (!(await confirmDelete(item.name))) {
            return;
        }

        void this._project.removeItem(item.ulid);
    }
}
