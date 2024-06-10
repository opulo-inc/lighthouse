/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { projectStore, type PartDefn, type ProjectState } from "@glimmer/core/project";
import { element, html, nothing, query, state, useStore } from "@glimmer/lit";
import type { GlDynamicTabs } from "@glimmer/ui/elements/dynamic-tabs";
import type { TabChangeEvent, TabCloseEvent } from "@glimmer/ui/elements/dynamic-tabs/dynamic-tabs";
import type { TitleButtonClickEvent } from "@glimmer/ui/elements/workbench/workbench-header";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/layout";
import "../../elements/workbench";
import "./parts-workbench-editor";
import "./parts-workbench-list";
import type { PartActionEvent } from "./parts-workbench-list";
import styles from "./parts-workbench.styles";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(projectStore)
    private _project?: ProjectState;

    @state()
    _openParts: Map<string, PartDefn> = new Map();

    @state()
    _currentPart: PartDefn | null = null;

    @query("gl-dynamic-tabs", true)
    _tabs!: GlDynamicTabs;

    private _renderPartForm() {
        const part = this._currentPart;
        if (!part) {
            return nothing;
        }
        return html`<gl-center>
            <gl-parts-workbench-editor .partDefn=${part}></gl-parts-workbench-editor>
        </gl-center>`;
    }

    override render() {
        if (!this._project) {
            return nothing;
        }

        const tabs = [];
        for (const part of this._openParts.values()) {
            tabs.push({ value: part.ulid, text: part.name, selected: part.ulid == this._currentPart?.ulid });
        }

        const partsList = html`<gl-parts-workbench-list
            @--part-action=${this._handlePartAction}></gl-parts-workbench-list>`;

        const partEditor = this._renderPartForm();

        const activeView = this._currentPart ? partEditor : partsList;

        return html`<gl-workbench-header @--title-button-click=${this._handleWorkbenchTitleClick}>
                <div slot="title">Parts</div>
                <gl-dynamic-tabs
                    slot="tabs"
                    .tabs=${tabs}
                    @--tab-change=${this._handleTabChange}
                    @--tab-close=${this._handleTabClose}></gl-dynamic-tabs>
                <gl-button slot="actions" action variant="secondary" icon="help"></gl-button>
                <gl-button slot="actions" quiet trailing-icon="add">New</gl-button>
            </gl-workbench-header>
            <gl-stack> ${activeView} </gl-stack>`;
    }

    private _handlePartAction(e: PartActionEvent) {
        e.stopPropagation();
        if (!e.part) {
            return;
        }
        this._openParts.set(e.ulid, e.part);
        this._currentPart = e.part;
    }

    private _handleTabChange(e: TabChangeEvent) {
        if (!e.tab) {
            this._currentPart = null;
        } else {
            this._currentPart = this._openParts.get(e.tab.value) ?? null;
        }
    }

    private _handleTabClose(e: TabCloseEvent) {
        this._openParts.delete(e.tab.value);
    }

    private _handleWorkbenchTitleClick(e: TitleButtonClickEvent) {
        this._currentPart = null;
        this._tabs.selected = null;
    }
}
