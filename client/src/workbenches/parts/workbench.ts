/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore as yrsaUseStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { type TitleButtonClickEvent } from "../base";
import { EditorGroupController } from "../base/editors2/group-controller";
import { editorGroupStore } from "./store";
import styles from "./workbench.styles";

import "../base/workbench-header";
import "../base/workbench-layout";
import "./editor";
import "./list";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _editorsStore = yrsaUseStore(this, editorGroupStore);
    private _editors = new EditorGroupController(this, editorGroupStore);

    private _renderItemEditor() {
        const editor = this._editorsStore.get().currentEditor;
        if (!editor) {
            return null;
        }

        return html`<gl-center grow="1">
            <gl-parts-workbench-editor></gl-parts-workbench-editor>
        </gl-center>`;
    }

    override render() {
        const tabs = this._editors.render({ tabName: (item) => item.name });
        const partsList = html`<gl-parts-workbench-list></gl-parts-workbench-list>`;
        const partEditor = this._renderItemEditor();

        const activeView = partEditor ?? partsList;

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header" @--title-button-click=${this._handleWorkbenchTitleClick}>
                <div slot="title">Parts</div>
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
