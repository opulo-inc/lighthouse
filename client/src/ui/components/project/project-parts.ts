/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { element, html, nothing, useStore } from "@glimmer/base/lit";
import { projectStore, type ProjectState, type ScriptDefn } from "@glimmer/core/project";
import { GlimmerElement } from "@glimmer/ui/internals";
import tableStyles from "@glimmer/ui/internals/table.styles";
import "../../elements/layout";
import "../debug";
import styles from "./project-parts.styles";

@element
export class GlProjectParts extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore(projectStore)
    private _project?: ProjectState;

    private _renderTable(headers: string[], body: unknown) {
        return html`<table>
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
                partDefn.name,
                partDefn.description,
                partDefn.package,
                partDefn.part_no,
                `${dims.x} x ${dims.y} x ${dims.z}`,
                script?.name ?? "None",
            );
        });

        return html`<sl-card>
            <div slot="header">Parts</div>
            ${this._renderTable(["Name", "Description", "Package", "Part #", "Size", "Vision"], parts_entries)}
        </sl-card>`;
    }

    override render() {
        if (!this._project) {
            return nothing;
        }

        return html`<gl-stack>${this._renderPartDefns()}</gl-stack>`;
    }
}
