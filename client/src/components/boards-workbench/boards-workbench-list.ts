/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { GlButton } from "@glimmer/elements/button";
import "@glimmer/elements/layout";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { projectStore, type ProjectState } from "@glimmer/stores/project";
import { WorkbenchItemActionEvent } from "../workbench/events";
import styles from "./boards-workbench-list.styles";

@element
export class GlBoardsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore(projectStore)
    private _project?: ProjectState;

    private _renderTable(headers: unknown, body: unknown) {
        return html`<table class="is-full-width">
            <colgroup>
                <col class="column-name" />
                <col class="column-parts" />
                <col class="column-fids" />
                <col class="column-actions" />
            </colgroup>
            <thead>
                <tr>
                    ${headers}
                </tr>
            </thead>
            <tbody>
                ${body}
            </tbody>
        </table>`;
    }

    override render() {
        const defns = this._project?.board_defns;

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

        return html`<div @click=${this._handleTableClick}>
            ${this._renderTable(
                html`
                    <th>Name</th>
                    <th align="right">Parts</th>
                    <th align="right">Fiducials</th>
                    <th></th>
                `,
                board_entries,
            )}
        </div>`;
    }

    private _handleTableClick(e: MouseEvent) {
        const target = e.composedPath().find((e) => {
            return e instanceof GlButton;
        }) as GlButton | null;

        const ulid = target?.dataset?.["boardUlid"];

        if (!ulid) {
            return;
        }

        const action = target.name;
        const board = this._project?.board_defns[ulid] ?? null;

        this.dispatchEvent(new WorkbenchItemActionEvent(action, ulid, board));
    }
}
