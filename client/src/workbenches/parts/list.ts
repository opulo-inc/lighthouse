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
export class GlPartsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    private _defns = useSelector(
        this,
        workbenchStore.select(({ partDefns, scriptDefns }) => ({ partDefns, scriptDefns })),
    );

    override render() {
        const { partDefns, scriptDefns } = this._defns.get();

        const body = Object.values(partDefns).map((partDefn) => {
            const dims = partDefn.dimensions;
            const script = partDefn.bottom_vision_script ? scriptDefns[partDefn.bottom_vision_script] : null;

            return html`<tr>
                <td><strong>${partDefn.name}</strong>${partDefn.description}</td>
                <td>${partDefn.package}<code>${dims.x}×${dims.y}×${dims.z} mm</code></td>
                <td>${partDefn.part_no}</td>
                <td>
                    <span class="ref">${script?.name ?? "None"}</span>
                </td>
                <td>
                    <gl-button-group spacing="2">
                        <gl-button name="edit" data-item-id=${partDefn.ulid} action icon="edit"></gl-button>
                        <gl-button
                            name="remove"
                            data-item-id=${partDefn.ulid}
                            action
                            variant="danger"
                            icon="delete"></gl-button>
                    </gl-button-group>
                </td>
            </tr>`;
        });

        return renderTable({
            headers: ["Name", "Package", "Part #", "Vision", ""],
            body,
            buttonClickHandler: this._handleItemAction,
        });
    }

    private _handleItemAction = makeItemActionHandler((id) => this._defns.get().partDefns[id], {
        edit: (item) => {
            editorGroupStore.get().openItem(item);
        },
        remove: async (item) => {
            if (!(await confirmDelete(item.name))) {
                return;
            }
            await workbenchStore.get().deletePart(item);
        },
    });
}
