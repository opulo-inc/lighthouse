/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { type TitleButtonClickEvent } from "../base";
import styles from "./workbench.styles";

import { useStore } from "@glimmer/common/yrsa";
import { EditorGroupController } from "../base/editors2";
import "../base/workbench-header";
import "../base/workbench-layout";
import "./editor";
import "./list";
import { editorGroupStore } from "./store";

@element
export class GlScriptsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _editorsStore = useStore(this, editorGroupStore);
    private _editors = new EditorGroupController(this, editorGroupStore);

    private _renderItemEditor() {
        const editor = this._editorsStore.get().currentEditor;
        if (!editor) {
            return null;
        }

        return html`<gl-center grow="1">
            <gl-scripts-workbench-editor></gl-scripts-workbench-editor>
        </gl-center>`;
    }

    override render() {
        const tabs = this._editors.render({ tabName: (item) => item.name });
        const list = html`<gl-scripts-workbench-list></gl-scripts-workbench-list>`;
        const editor = this._renderItemEditor();

        const activeView = editor ?? list;

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header" @--title-button-click=${this._handleWorkbenchTitleClick}>
                <div slot="title">Scripts</div>
                ${tabs}
                <gl-button slot="actions" quiet trailing-icon="add" @click=${this._handleNewClick}>New</gl-button>
            </gl-workbench-header>
            <gl-stack padding="3">${activeView}</gl-stack>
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
