/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/components/workbench";
import type { TitleButtonClickEvent } from "@glimmer/components/workbench";
import { GlimmerElement } from "@glimmer/elements/base";
import { confirm } from "@glimmer/elements/dialog";
import "@glimmer/elements/layout";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { makePartDefn, projectStore, type PartDefn, type ProjectState } from "@glimmer/stores/project";
import { WorkbenchEditorsController } from "../workbench/controller";
import { WorkbenchItemActionEvent } from "../workbench/events";
import "./parts-workbench-editor";
import "./parts-workbench-list";
import styles from "./parts-workbench.styles";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(projectStore)
    private _project?: ProjectState;

    private _editors = new WorkbenchEditorsController<PartDefn>(this, {
        id: (item) => item.ulid,
        tabName: (item) => item.name,
    });

    private _renderItemEditor() {
        const { current } = this._editors;

        if (!current) {
            return null;
        }

        return html`<gl-center grow="1">
            <gl-parts-workbench-editor .state=${current}></gl-parts-workbench-editor>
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

    private async _handleItemAction({ item, action }: WorkbenchItemActionEvent<PartDefn>) {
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

    /* Private state mutators */

    private async _maybeRemoveItem(part: PartDefn | null) {
        if (!part) {
            return;
        }

        if (!(await confirm(`Are you sure you want to delete ${part.name}?`))) {
            return;
        }

        void projectStore.removeItem(part.ulid);
    }
}
