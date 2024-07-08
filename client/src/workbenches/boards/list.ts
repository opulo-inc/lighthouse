/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";
import { confirmDelete, makeItemActionHandler, renderTable } from "../base";
import styles from "./list.styles";
import { editorGroupStore, workbenchStore } from "./store";

@element
export class GlBoardsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    private _boardDefns = useSelector(
        this,
        workbenchStore.select(({ boardDefns }) => boardDefns),
    );

    override render() {
        const boardDefns = this._boardDefns.get();

        const body = Object.values(boardDefns).map(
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

    private _itemActionHandler = makeItemActionHandler((id) => workbenchStore.get().boardDefns[id], {
        edit: (board) => {
            editorGroupStore.get().openItem(board);
        },
        remove: async (board) => {
            if (!(await confirmDelete(board.name))) {
                return;
            }
            await workbenchStore.get().deleteBoard(board);
        },
    });
}
