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
export class GlScriptsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    private _defns = useSelector(
        this,
        workbenchStore.select(({ scriptDefns }) => scriptDefns),
    );

    override render() {
        const defns = this._defns.get();

        const body = Object.values(defns).map((scriptDefn) => {
            return html`<tr>
                <td><strong>${scriptDefn.name}</strong></td>
                <td>
                    <gl-button-group spacing="2">
                        <gl-button name="edit" data-item-id=${scriptDefn.ulid} action icon="edit"></gl-button>
                        <gl-button
                            name="remove"
                            data-item-id=${scriptDefn.ulid}
                            action
                            variant="danger"
                            icon="delete"></gl-button>
                    </gl-button-group>
                </td>
            </tr>`;
        });

        return renderTable({
            headers: ["Name", ""],
            body,
            buttonClickHandler: this._handleItemAction,
        });
    }

    private _handleItemAction = makeItemActionHandler((id) => this._defns.get()[id], {
        edit: (item) => {
            editorGroupStore.get().openItem(item);
        },
        remove: async (item) => {
            if (!(await confirmDelete(item.name))) {
                return;
            }
            await workbenchStore.get().deleteScript(item);
        },
    });
}
