/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { projectStore, type PartDefn, type ProjectState } from "@glimmer/core/project";
import { element, html, nothing, state, useStore } from "@glimmer/lit";
import type { TabChangeEvent, TabCloseEvent } from "@glimmer/ui/elements/dynamic-tabs/dynamic-tabs";
import type { TitleButtonClickEvent } from "@glimmer/ui/elements/workbench/workbench-header";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/layout";
import "../../elements/workbench";
import "./parts-workbench-editor";
import "./parts-workbench-list";
import { PartActionEvent } from "./parts-workbench-list";
import styles from "./parts-workbench.styles";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(projectStore)
    private _project?: ProjectState;

    @state()
    private _openItems: Map<string, PartDefn> = new Map();

    @state()
    private _currentItem: string | null = null;

    private _renderPartForm() {
        const part = this._currentItem ? this._openItems.get(this._currentItem) : null;
        if (!part) {
            return null;
        }
        return html`<gl-center grow="1">
            <gl-parts-workbench-editor .partDefn=${part}></gl-parts-workbench-editor>
        </gl-center>`;
    }

    private _renderTabs() {
        const tabs = [];

        for (const p of this._openItems.values()) {
            tabs.push(
                html`<gl-dynamic-tab value=${p.ulid} ?selected=${p.ulid == this._currentItem}
                    >${p.name}</gl-dynamic-tab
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

    private _handleWorkbenchTitleClick(e: TitleButtonClickEvent) {
        this._currentItem = null;
    }

    private _handlePartAction({ part }: PartActionEvent) {
        if (!part) {
            return;
        }
        if (!this._openItems.has(part.ulid)) {
            this._openItems.set(part.ulid, { ...part });
        }
        this._currentItem = part.ulid;
    }

    private _handleNewClick() {
        if (!this._openItems.has("$new")) {
            this._openItems.set("$new", {
                ulid: "$new",
                name: "",
                description: "",
                package: "",
                part_no: "",
                dimensions: { x: "0", y: "0", z: "0" },
                fields: {},
                bottom_vision_script: "",
            });
        }
        this._currentItem = "$new";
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
}
