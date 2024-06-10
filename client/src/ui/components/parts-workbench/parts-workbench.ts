/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { projectStore, type PartDefn, type ProjectState, type ScriptDefn } from "@glimmer/core/project";
import { element, html, nothing, state, useStore } from "@glimmer/lit";
import { GlButton } from "@glimmer/ui/elements";
import { GlimmerElement } from "@glimmer/ui/internals";
import tableStyles from "@glimmer/ui/internals/table.styles";
import "../../elements/layout";
import "../../elements/workbench";
import "../debug";
import styles from "./parts-workbench.styles";

@element
export class GlPartsWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore(projectStore)
    private _project?: ProjectState;

    private _renderTable(headers: string[], body: unknown) {
        return html`<table class="is-full-width">
            <thead>
                <tr>
                    ${headers.map((h) => html`<th>${h}</th>`)}
                </tr>
            </thead>
            <tbody>
                ${body}
            </tbody>
        </table>`;
    }

    private _renderTableRow(...items: unknown[]) {
        return html`<tr>
            ${items.map((i) => html`<td>${i}</td>`)}
        </tr>`;
    }

    private _renderPartDefns() {
        const defns = this._project?.part_defns;

        if (!defns) {
            return nothing;
        }

        const parts_entries = Object.values(defns).map((partDefn) => {
            const dims = partDefn.dimensions;
            const script = projectStore.resolve<ScriptDefn>(partDefn.bottom_vision_script);
            return this._renderTableRow(
                html`<strong>${partDefn.name}</strong><br />${partDefn.description}`,
                html`${partDefn.package}<br /><code>${dims.x}×${dims.y}×${dims.z} mm</code>`,
                partDefn.part_no,
                html`<span class="ref">${script?.name ?? "None"}</span>`,
                html` <gl-button-group spacing="2">
                    <gl-button data-part-ulid=${partDefn.ulid} action icon="edit"></gl-button>
                    <gl-button data-part-ulid=${partDefn.ulid} action variant="secondary" icon="copy_all"></gl-button>
                    <gl-button data-part-ulid=${partDefn.ulid} action variant="danger" icon="delete"></gl-button>
                </gl-button-group>`,
            );
        });

        return html`<div @click=${this._handleTableClick}>
            ${this._renderTable(["Name", "Package", "Part #", "Vision", ""], parts_entries)}
        </div>`;
    }

    private _handleTableClick(e: MouseEvent) {
        const target = e.composedPath().find((e) => {
            return e instanceof GlButton;
        }) as GlButton | null;

        const ulid = target?.dataset?.["partUlid"];

        if (!ulid) {
            return;
        }

        this._selectedPart = this._project?.part_defns[ulid] ?? null;
    }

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
                <gl-stack grow="1"> ${this._renderPartDefns()} </gl-stack>
                ${this._renderPartForm()}
            </gl-stack>`;
    }
}
