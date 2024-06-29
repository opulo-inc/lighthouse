/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, useStore } from "@glimmer/lit";
import { type BoardDefn } from "@glimmer/stores/project";
import { confirmDelete, EditorGroupController, type ItemActionEvent, type TitleButtonClickEvent } from "../base";
import { boardsWorbenchStore } from "./store";
import styles from "./workbench.styles";

import "./editor";
import "./list";

@element
export class GlBoardsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    public store = boardsWorbenchStore;

    private _editors = new EditorGroupController(this, this.store.editorGroup);

    private _renderItemEditor() {
        const { current } = this._editors;
        if (!current) {
            return null;
        }

        return html`<gl-boards-workbench-editor
            .store=${this.store}
            .editorId=${current.id}></gl-boards-workbench-editor>`;
    }

    override render() {
        const tabs = this._editors.renderTabs({ tabName: (item) => item.name });
        const boardsList = html`<gl-boards-workbench-list
            .store=${this.store}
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
        this._editors.openNew();
    }

    /* Private state mutators */

    private async _maybeRemoveItem(board: BoardDefn) {
        if (!(await confirmDelete(board.name))) {
            return;
        }

        void this.store.removeBoard(board);
    }
}
