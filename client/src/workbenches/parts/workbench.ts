/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { makePartDefn, projectStore, type PartDefn } from "@glimmer/stores/project";
import {
    confirmDelete,
    EditorGroupController,
    ItemActionEvent,
    type EditorState,
    type IEditorGroupCallbacks,
    type TitleButtonClickEvent,
} from "../base";
import styles from "./workbench.styles";

import { wait } from "@glimmer/common/async";
import "./editor";
import "./list";

@element
export class GlPartsWorkbench extends GlimmerElement implements IEditorGroupCallbacks<PartDefn> {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    private _project = projectStore;

    private _editors = new EditorGroupController<PartDefn>(this, {
        id: (item) => item.ulid,
        tabName: (item) => item.name,
    });

    private _renderItemEditor() {
        const { current } = this._editors;

        if (!current) {
            return null;
        }

        return html`<gl-center grow="1">
            <gl-parts-workbench-editor .store=${current}></gl-parts-workbench-editor>
        </gl-center>`;
    }

    override render() {
        if (!this._project) {
            return nothing;
        }

        const tabs = this._editors.renderTabs();
        const partsList = html`<gl-parts-workbench-list
            @--workbench-item-action=${this._handleItemAction}></gl-parts-workbench-list>`;
        const partEditor = this._renderItemEditor();

        const activeView = partEditor ?? partsList;

        return html`<gl-workbench-header @--title-button-click=${this._handleWorkbenchTitleClick}>
                <div slot="title">Parts</div>
                ${tabs}
                <gl-button slot="actions" quiet trailing-icon="add" @click=${this._handleNewClick}>New</gl-button>
            </gl-workbench-header>
            <gl-stack grow="1" padding="3">${activeView}</gl-stack>`;
    }

    /* Event handlers */

    private _handleWorkbenchTitleClick(e: TitleButtonClickEvent) {
        this._editors.deselect();
    }

    private async _handleItemAction({ item, action }: ItemActionEvent<PartDefn>) {
        if (action == "edit") {
            return this._editors.open(item);
        } else if (action == "remove") {
            return this._maybeRemoveItem(item);
        }
    }

    private _handleNewClick() {
        const part = makePartDefn();
        this._editors.open(part, { valid: false, modified: true });
    }

    /* Workbench callbacks */

    async editorSubmittedCallback({ item }: EditorState<PartDefn>) {
        await wait(3000); // TODO: Remove, this is just for testing
        await projectStore.updateItem(item);
        return true;
    }

    /* Private state mutators */

    private async _maybeRemoveItem(part: PartDefn | null) {
        if (!part) {
            return;
        }

        if (!(await confirmDelete(part.name))) {
            return;
        }

        void this._project.removeItem(part.ulid);
    }
}
