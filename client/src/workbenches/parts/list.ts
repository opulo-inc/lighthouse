/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { confirmDelete } from "../base";
import { makeItemActionHandler, renderTable } from "../base/table";
import styles from "./list.styles";
import type { PartsWorkbenchStore } from "./store";

@element
export class GlPartsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore()
    public store?: PartsWorkbenchStore;

    override render() {
        const { store } = this;
        if (!store) {
            return nothing;
        }

        const defns = store.getParts();

        const body = Object.values(defns).map((partDefn) => {
            const dims = partDefn.dimensions;
            const script = store.getPartScriptDefn(partDefn.bottom_vision_script);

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

    private _handleItemAction = makeItemActionHandler((id) => this.store?.getPart(id), {
        edit: (part) => {
            this.store?.editorGroup.addEditor(part);
        },
        remove: async (part) => {
            if (!(await confirmDelete(part.name))) {
                return;
            }
            await this.store?.removePart(part);
        },
    });
}
