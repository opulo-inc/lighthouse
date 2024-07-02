/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, useStore } from "@glimmer/lit";
import { EditorGroupTabsController, type TitleButtonClickEvent } from "../base";
import { partsWorkbenchStore } from "./store";
import styles from "./workbench.styles";

import "../base/workbench-header";
import "../base/workbench-layout";
import "./editor";
import "./list";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    public store = partsWorkbenchStore;

    private _editors = new EditorGroupTabsController(this, this.store.editorGroup);

    private _renderItemEditor() {
        const editor = this.store.editorGroup.currentEditor;
        if (!editor) {
            return null;
        }

        return html`<gl-center grow="1">
            <gl-parts-workbench-editor></gl-parts-workbench-editor>
        </gl-center>`;
    }

    override render() {
        const tabs = this._editors.render({ tabName: (item) => item.name });
        const partsList = html`<gl-parts-workbench-list .store=${this.store}></gl-parts-workbench-list>`;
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
        this.store.editorGroup.currentEditorId = null;
    }

    private _handleNewClick() {
        this.store.editorGroup.addEditor();
    }
}
