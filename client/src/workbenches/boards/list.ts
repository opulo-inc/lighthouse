/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { type BoardDefn } from "@glimmer/stores/project";
import { confirmDelete } from "../base";
import { renderTable } from "../base/table";
import styles from "./list.styles";
import type { BoardsWorkbenchStore } from "./store";

@element
export class GlBoardsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore()
    public store?: BoardsWorkbenchStore;

    override render() {
        const { store } = this;
        if (!store) {
            return nothing;
        }

        const defns = store.getBoards();

        const body = Object.values(defns).map(
            (boardDefn) =>
                html`<tr>
                    <td><strong>${boardDefn.name}</strong>${boardDefn.description}</td>
                    <td align="right">${Object.values(boardDefn.part_defns).length}</td>
                    <td align="right">${Object.values(boardDefn.fiducial_defns).length}</td>
                    <td>
                        <gl-button-group spacing="2">
                            <gl-button name="edit" data-item-ulid=${boardDefn.ulid} action icon="edit"></gl-button>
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

        return renderTable({
            headers: ["Name", { text: "Parts", align: "right" }, { text: "Fiducials", align: "right" }, ""],
            body,
            buttonClickHandler: this._handleItemActionButtonClick,
        });
    }

    private _handleItemActionButtonClick({ source: { name: action, dataset } }: ButtonClickEvent) {
        const ulid = dataset["itemUlid"];
        if (!ulid) {
            return;
        }

        const board = this.store?.getBoard(ulid);
        if (!board) {
            return;
        }

        switch (action) {
            case "edit":
                return this._handleEdit(board);
            case "remove":
                return this._handleRemove(board);
            default:
                return;
        }
    }

    private _handleEdit(board: BoardDefn) {
        this.store?.editorGroup.addEditor(board);
    }

    private async _handleRemove(board: BoardDefn) {
        if (!(await confirmDelete(board.name))) {
            return;
        }
        await this.store?.removeBoard(board);
    }
}
