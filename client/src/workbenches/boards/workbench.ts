/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { type TitleButtonClickEvent } from "../base";
import { EditorGroupController } from "../base/editors2";
import { editorGroupStore } from "./store";
import styles from "./workbench.styles";

import "../base/workbench-header";
import "../base/workbench-layout";
import "./editor";
import "./list";

@element
export class GlBoardsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _editorsStore = useStore(this, editorGroupStore);
    private _editors = new EditorGroupController(this, editorGroupStore);

    private _renderItemEditor() {
        const editor = this._editorsStore.get().currentEditor;
        if (!editor) {
            return null;
        }

        return html`<gl-boards-workbench-editor></gl-boards-workbench-editor>`;
    }

    override render() {
        const tabs = this._editors.render({ tabName: (item) => item.name });
        const boardsList = html`<gl-boards-workbench-list></gl-boards-workbench-list>`;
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
        editorGroupStore.get().setCurrentEditor(null);
    }

    private _handleNewClick() {
        editorGroupStore.get().openItem(null);
    }
}
