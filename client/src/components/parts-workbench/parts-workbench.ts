/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/components/workbench";
import type { TitleButtonClickEvent } from "@glimmer/components/workbench";
import { GlimmerElement } from "@glimmer/elements/base";
import type { TabChangeEvent, TabCloseEvent } from "@glimmer/elements/dynamic-tabs";
import "@glimmer/elements/layout";
import { element, html, nothing, state, useStore } from "@glimmer/lit";
import { makePartDefn, projectStore, type PartDefn, type ProjectState } from "@glimmer/stores/project";
import "./parts-workbench-editor";
import type { PartDefnEditorState } from "./parts-workbench-editor";
import "./parts-workbench-list";
import { PartActionEvent } from "./parts-workbench-list";
import styles from "./parts-workbench.styles";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(projectStore)
    private _project?: ProjectState;

    @state()
    private _openItems: Map<string, PartDefnEditorState> = new Map();

    @state()
    private _currentItem: string | null = null;

    private _renderPartForm() {
        const item = this._currentItem ? this._openItems.get(this._currentItem) : null;
        if (!item) {
            return null;
        }
        return html`<gl-center grow="1">
            <gl-parts-workbench-editor
                .state=${item}
                @--editor-change=${this._handleEditorChange}
                @--editor-close=${this._handleEditorClose}></gl-parts-workbench-editor>
        </gl-center>`;
    }

    private _renderTabs() {
        const tabs = [];

        for (const p of this._openItems.values()) {
            tabs.push(
                html`<gl-dynamic-tab
                    value=${p.part.ulid}
                    icon="memory"
                    ?selected=${p.part.ulid == this._currentItem}
                    ?modified=${p.modified}
                    >${p.part.name || "Untitled"}</gl-dynamic-tab
                >`,
            );
        }

        return html`<gl-dynamic-tabs
            slot="tabs"
            @--tab-change=${this._handleTabChange}
            @--tab-close=${this._handleTabClose}>
            ${tabs}
        </gl-dynamic-tabs>`;
    }

    override render() {
        if (!this._project) {
            return nothing;
        }

        const partsList = html`<gl-parts-workbench-list
            @--part-action=${this._handlePartAction}></gl-parts-workbench-list>`;

        const partEditor = this._renderPartForm();

        const activeView = partEditor ?? partsList;

        return html`<gl-workbench-header @--title-button-click=${this._handleWorkbenchTitleClick}>
                <div slot="title">Parts</div>
                ${this._renderTabs()}
                <gl-button slot="actions" quiet trailing-icon="add" @click=${this._handleNewClick}>New</gl-button>
            </gl-workbench-header>
            <gl-stack grow="1" padding="3">${activeView}</gl-stack>`;
    }

    private _openItemForEditing(part: PartDefn | null, initial?: Partial<PartDefnEditorState>) {
        if (!part) {
            return;
        }
        if (!this._openItems.has(part.ulid)) {
            this._openItems.set(part.ulid, { part: { ...part }, modified: false, valid: true, ...initial });
        }
        this._currentItem = part.ulid;
    }

    private _maybeRemoveItem(part: PartDefn | null) {
        if (!part) {
            return;
        }

        // TODO: Replace this with a nicer modal
        if (!window.confirm("Are you sure?")) {
            return;
        }

        void projectStore.removeItem(part.ulid);
    }

    private _handleWorkbenchTitleClick(e: TitleButtonClickEvent) {
        this._currentItem = null;
    }

    private _handlePartAction({ part, action }: PartActionEvent) {
        if (action == "edit") {
            return this._openItemForEditing(part);
        } else if (action == "remove") {
            return this._maybeRemoveItem(part);
        }
    }

    private _handleNewClick() {
        const part = makePartDefn();
        this._openItemForEditing(part, { valid: false, modified: true });
    }

    private _handleTabClose({ tab, next }: TabCloseEvent) {
        if (tab.selected) {
            this._currentItem = next?.value ?? null;
        }
        this._openItems.delete(tab.value);
        this.requestUpdate();
    }

    private _handleTabChange({ tab }: TabChangeEvent) {
        this._currentItem = tab?.value ?? null;
    }

    private _handleEditorChange() {
        this.requestUpdate();
    }

    private _handleEditorClose() {
        if (this._currentItem) {
            this._openItems.delete(this._currentItem);
        }
        this._currentItem = null;
    }
}
