/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlButton, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { projectStore, type BoardDefn } from "@glimmer/stores/project";
import { WorkbenchItemActionEvent } from "../base";
import styles from "./list.styles";

@element
export class GlBoardsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore()
    private _project = projectStore;

    private _renderTable(body: unknown) {
        return html`<table class="is-full-width">
            <colgroup>
                <col class="column-name" />
                <col class="column-parts" />
                <col class="column-fids" />
                <col class="column-actions" />
            </colgroup>
            <thead>
                <tr>
                    <th>Name</th>
                    <th align="right">Parts</th>
                    <th align="right">Fiducials</th>
                    <th></th>
                </tr>
            </thead>
            <tbody>
                ${body}
            </tbody>
        </table>`;
    }

    override render() {
        const defns = this._project.state?.board_defns;

        if (!defns) {
            return nothing;
        }

        const board_entries = Object.values(defns).map(
            (boardDefn) =>
                html`<tr>
                    <td><strong>${boardDefn.name}</strong>${boardDefn.description}</td>
                    <td align="right">${Object.values(boardDefn.part_defns).length}</td>
                    <td align="right">${Object.values(boardDefn.fiducial_defns).length}</td>
                    <td>
                        <gl-button-group spacing="2">
                            <gl-button name="edit" data-board-ulid=${boardDefn.ulid} action icon="edit"></gl-button>
                            <gl-button
                                name="remove"
                                data-board-ulid=${boardDefn.ulid}
                                action
                                variant="danger"
                                icon="delete"></gl-button>
                        </gl-button-group>
                    </td>
                </tr>`,
        );

        return html`<div @click=${this._handleTableClick}>${this._renderTable(board_entries)}</div>`;
    }

    private _handleTableClick(e: MouseEvent) {
        const target = e.composedPath().find((e) => {
            return e instanceof GlButton;
        }) as GlButton | null;

        const ulid = target?.dataset?.["boardUlid"];
        if (!ulid) {
            return;
        }

        const board = this._project.state?.board_defns?.[ulid];
        if (!board) {
            return;
        }

        const action = target.name;

        this.dispatchEvent(new WorkbenchItemActionEvent<BoardDefn>(board, action));
    }
}
