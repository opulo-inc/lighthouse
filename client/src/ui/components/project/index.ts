/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { element, html, nothing, useStore } from "@glimmer/base/lit";
import { projectStore, type BoardDefn, type PartDefn, type ProjectState, type ScriptDefn } from "@glimmer/core/project";
import "@glimmer/ui/elements/layout";
import "@glimmer/ui/elements/shoelace";
import { GlimmerElement } from "@glimmer/ui/internals";
import tableStyles from "@glimmer/ui/internals/table.styles";
import "../debug";

@element
export class GlProjectDemo extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles];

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

    private _renderBoardDefn(boardDefn: BoardDefn) {
        const parts_entries = Object.values(boardDefn.part_defns).map((boardPartDefn, index) => {
            const partDefn = projectStore.resolve<PartDefn>(boardPartDefn.part);
            const loc = boardPartDefn.location;
            return this._renderTableRow(
                index,
                boardPartDefn.reference,
                boardPartDefn.value,
                boardPartDefn.package,
                partDefn?.name ?? "None",
                `${loc.x}, ${loc.y}, ${loc.rotation}°`,
                loc.side,
            );
        });

        return html`<gl-stack spacing="3">
            <h3>${boardDefn.name}</h3>
            <p>${boardDefn.description}</p>
            ${this._renderTable(["#", "Ref", "Val", "Package", "Part", "Location", "Side"], parts_entries)}
        </gl-stack>`;
    }

    private _renderBoardDefns() {
        const defns = this._project?.board_defns;

        if (!defns) {
            return nothing;
        }

        return html`<sl-card>
            <div slot="header">Boards</div>
            ${Object.values(defns).map((defn) => this._renderBoardDefn(defn))}
        </sl-card>`;
    }

    override render() {
        if (!this._project) {
            return nothing;
        }

        return html`<gl-stack> ${this._renderBoardDefns()} ${this._renderPartDefns()} </gl-stack>
            <gl-debug-show-object .object=${this._project}></gl-debug-show-object>`;
    }
}
