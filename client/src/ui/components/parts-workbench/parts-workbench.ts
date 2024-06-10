/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { projectStore, type PartDefn, type ProjectState } from "@glimmer/core/project";
import { element, html, nothing, state, useStore } from "@glimmer/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import tableStyles from "@glimmer/ui/internals/table.styles";
import "../../elements/layout";
import "../../elements/workbench";
import "../debug";
import "./parts-workbench-list";
import type { PartActionEvent } from "./parts-workbench-list";
import styles from "./parts-workbench.styles";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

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
        return html`<sl-card style="width: 500px">
            <div slot="header">Part</div>
            <form>
                <gl-stack>
                    <gl-text-field label="Name" value=${part.name}></gl-text-field>
                    <gl-text-field label="Description" value=${part.description}></gl-text-field>
                    <gl-text-field label="Part number" value=${part.part_no}></gl-text-field>
                    <gl-text-field label="Package" value=${part.package}></gl-text-field>
                    <gl-button-group>
                        <gl-text-field label="Length" type="number" value=${part.dimensions.x}></gl-text-field>
                        <span>x</span>
                        <gl-text-field label="Width" type="number" value=${part.dimensions.y}></gl-text-field>
                        <span>x</span>
                        <gl-text-field label="Height" type="number" value=${part.dimensions.z}></gl-text-field>
                    </gl-button-group>
                    <gl-text-field label="Vision" value=${part.bottom_vision_script}></gl-text-field>
                    <gl-button-group align="right">
                        <gl-button variant="secondary">Cancel</gl-button>
                        <gl-button>Save</gl-button>
                    </gl-button-group>
                </gl-stack>
            </form>
        </sl-card>`;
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
