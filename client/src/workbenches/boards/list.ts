/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, useStore } from "@glimmer/lit";
import { confirmDelete } from "../base";
import { makeItemActionHandler, renderTable } from "../base/table";
import styles from "./list.styles";
import type { BoardsWorkbenchStore } from "./store";

@element
export class GlBoardsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore()
    public store?: BoardsWorkbenchStore;

    override render() {
        const defns = this.store?.getBoards() ?? {};

        const body = Object.values(defns).map(
            (boardDefn) =>
                html`<tr>
                    <td><strong>${boardDefn.name}</strong>${boardDefn.description}</td>
                    <td align="right">${Object.values(boardDefn.part_defns).length}</td>
                    <td align="right">${Object.values(boardDefn.fiducial_defns).length}</td>
                    <td>
                        <gl-button-group spacing="2">
                            <gl-button name="edit" data-item-id=${boardDefn.ulid} action icon="edit"></gl-button>
                            <gl-button
                                name="remove"
                                data-board-id=${boardDefn.ulid}
                                action
                                variant="danger"
                                icon="delete"></gl-button>
                        </gl-button-group>
                    </td>
                </tr>`,
        );

        return renderTable({
            headers: ["Name", { text: "Parts", align: "right" }, { text: "Fiducials", align: "right" }, ""],
            body,
            buttonClickHandler: this._itemActionHandler,
        });
    }

    private _itemActionHandler = makeItemActionHandler((id) => this.store?.getBoard(id), {
        edit: (board) => {
            this.store?.editorGroup.addEditor(board);
        },
        remove: async (board) => {
            if (!(await confirmDelete(board.name))) {
                return;
            }
            await this.store?.removeBoard(board);
        },
    });
}
