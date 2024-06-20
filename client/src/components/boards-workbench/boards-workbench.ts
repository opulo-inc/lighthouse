/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, nothing, useStore } from "@glimmer/lit";
import styles from "./boards-workbench.styles";

import { confirm } from "@glimmer/elements/dialog";
import { makeBoardDefn, projectStore, type BoardDefn, type ProjectState } from "@glimmer/stores/project";
import type { TitleButtonClickEvent } from "../workbench";
import { WorkbenchEditorsController } from "../workbench/controller";
import type { WorkbenchItemActionEvent } from "../workbench/events";
import "./boards-workbench-editor";
import "./boards-workbench-list";

@element
export class GlBoardsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(projectStore)
    private _project?: ProjectState;

    private _editors = new WorkbenchEditorsController<BoardDefn>(this, {
        id: (item) => item.ulid,
        tabName: (item) => item.name,
    });

    private _renderItemEditor() {
        const { current } = this._editors;

        if (!current) {
            return null;
        }

        return html`<gl-center grow="1">
            <gl-boards-workbench-editor .state=${current}></gl-boards-workbench-editor>
        </gl-center>`;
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
            <gl-stack grow="1" padding="3">${activeView}</gl-stack>`;
    }

    /* Event handlers */

    private _handleWorkbenchTitleClick(e: TitleButtonClickEvent) {
        this._editors.deselect();
    }

    private async _handleItemAction({ item, action }: WorkbenchItemActionEvent<BoardDefn>) {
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

        if (!(await confirm(`Are you sure you want to delete ${item.name}?`))) {
            return;
        }

        void projectStore.removeItem(item.ulid);
    }
}
