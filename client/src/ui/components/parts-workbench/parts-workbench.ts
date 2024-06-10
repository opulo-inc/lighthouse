/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { projectStore, type PartDefn, type ProjectState } from "@glimmer/core/project";
import { element, html, nothing, state, useStore } from "@glimmer/lit";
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
    _selectedPart: PartDefn | null = null;

    private _renderPartForm() {
        const part = this._selectedPart;
        if (!part) {
            return html`<sl-card style="width: 500px">
                <div slot="header">Part</div>
                <p>Select a part</p>
            </sl-card>`;
        }
        return html`<gl-parts-workbench-editor .partDefn=${part}></gl-parts-workbench-editor>`;
    }

    override render() {
        if (!this._project) {
            return nothing;
        }

        return html`<gl-workbench-header>
                <div slot="title">Parts</div>
            </gl-workbench-header>
            <gl-stack horizontal>
                <gl-stack grow="1">
                    <gl-parts-workbench-list @--part-action=${this._handlePartAction}></gl-parts-workbench-list>
                </gl-stack>
                ${this._renderPartForm()}
            </gl-stack>`;
    }

    private _handlePartAction(e: PartActionEvent) {
        e.stopPropagation();
        this._selectedPart = e.part;
    }
}
