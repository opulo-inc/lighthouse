/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlButton, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { type PartDefn, projectStore, type ScriptDefn } from "@glimmer/stores/project";
import { WorkbenchItemActionEvent } from "../base/events";
import styles from "./list.styles";

@element
export class GlPartsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore()
    private _project = projectStore;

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

    override render() {
        const defns = this._project.state?.part_defns;

        if (!defns) {
            return nothing;
        }

        const parts_entries = Object.values(defns).map((partDefn) => {
            const dims = partDefn.dimensions;
            const script = this._project.resolve<ScriptDefn>(partDefn.bottom_vision_script);
            return this._renderTableRow(
                html`<strong>${partDefn.name}</strong>${partDefn.description}`,
                html`${partDefn.package}<code>${dims.x}×${dims.y}×${dims.z} mm</code>`,
                partDefn.part_no,
                html`<span class="ref">${script?.name ?? "None"}</span>`,
                html`<gl-button-group spacing="2">
                    <gl-button name="edit" data-part-ulid=${partDefn.ulid} action icon="edit"></gl-button>
                    <gl-button
                        name="remove"
                        data-part-ulid=${partDefn.ulid}
                        action
                        variant="danger"
                        icon="delete"></gl-button>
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
        const part = this._project.state?.part_defns?.[ulid];
        if (!part) {
            return;
        }

        const action = target.name;

        this.dispatchEvent(new WorkbenchItemActionEvent<PartDefn>(part, action));
    }
}
