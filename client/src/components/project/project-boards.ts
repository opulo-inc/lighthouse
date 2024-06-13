/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/layout";
import "@glimmer/elements/panel";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { projectStore, type BoardDefn, type PartDefn, type ProjectState } from "@glimmer/stores/project";
import "../debug";
import styles from "./project-boards.styles";

@element
export class GlProjectBoards extends GlimmerElement {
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

        return html`<gl-panel>
            <div slot="header">Boards</div>
            ${Object.values(defns).map((defn) => this._renderBoardDefn(defn))}
        </gl-panel>`;
    }

    override render() {
        if (!this._project) {
            return nothing;
        }

        return html`<gl-stack>${this._renderBoardDefns()}</gl-stack>`;
    }
}
