/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, useStore } from "@glimmer/lit";
import { EditorGroupTabsController, type TitleButtonClickEvent } from "../base";
import { boardsWorbenchStore } from "./store";
import styles from "./workbench.styles";

import "../base/workbench-header";
import "../base/workbench-layout";
import "./editor";
import "./list";

@element
export class GlBoardsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    public store = boardsWorbenchStore;

    private _editors = new EditorGroupTabsController(this, this.store.editorGroup);

    private _renderItemEditor() {
        if (!this.store.editorGroup.currentEditor) {
            return null;
        }

        return html`<gl-boards-workbench-editor .store=${this.store}></gl-boards-workbench-editor>`;
    }

    override render() {
        const tabs = this._editors.render({ tabName: (item) => item.name });
        const boardsList = html`<gl-boards-workbench-list .store=${this.store}></gl-boards-workbench-list>`;
        const boardEditor = this._renderItemEditor();

        const activeView = boardEditor ?? boardsList;

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header" @--title-button-click=${this._handleWorkbenchTitleClick}>
                <div slot="title">Boards</div>
                ${tabs}
                <gl-button slot="actions" quiet trailing-icon="add" @click=${this._handleNewClick}>New</gl-button>
            </gl-workbench-header>
            <main>${activeView}</main>
        </gl-workbench-layout>`;
    }

    /* Event handlers */

    private _handleWorkbenchTitleClick(e: TitleButtonClickEvent) {
        this.store.editorGroup.currentEditorId = null;
    }

    private _handleNewClick() {
        this.store.editorGroup.addEditor();
    }
}
