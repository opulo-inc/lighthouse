/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, useStore } from "@glimmer/lit";
import { type PartDefn } from "@glimmer/stores/project";
import { confirmDelete, EditorGroupController, ItemActionEvent, type TitleButtonClickEvent } from "../base";
import { partsWorkbenchStore } from "./store";
import styles from "./workbench.styles";

import "./editor";
import "./list";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    public store = partsWorkbenchStore;

    private _editors = new EditorGroupController<PartDefn>(this, this.store.editorGroup);

    private _renderItemEditor() {
        const { current } = this._editors;

        if (!current) {
            return null;
        }

        return html`<gl-center grow="1">
            <gl-parts-workbench-editor .store=${this.store} .editorId=${current.id}></gl-parts-workbench-editor>
        </gl-center>`;
    }

    override render() {
        const tabs = this._editors.renderTabs({ tabName: (item) => item.name });
        const partsList = html`<gl-parts-workbench-list
            .store=${this.store}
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
        this._editors.openNew();
    }

    /* Private state mutators */

    private async _maybeRemoveItem(part: PartDefn) {
        if (!(await confirmDelete(part.name))) {
            return;
        }

        await this.store.removePart(part);
    }
}
