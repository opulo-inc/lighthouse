/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { type PartDefn } from "@glimmer/stores/project";
import { confirmDelete } from "../base";
import { renderTable } from "../base/table";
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
                        <gl-button name="edit" data-item-ulid=${partDefn.ulid} action icon="edit"></gl-button>
                        <gl-button
                            name="remove"
                            data-item-ulid=${partDefn.ulid}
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
            buttonClickHandler: this._handleItemActionButtonClick,
        });
    }

    private _handleItemActionButtonClick({ source: { name: action, dataset } }: ButtonClickEvent) {
        const ulid = dataset["itemUlid"];
        if (!ulid) {
            return;
        }

        const part = this.store?.getPart(ulid);
        if (!part) {
            return;
        }

        switch (action) {
            case "edit":
                return this._handleEdit(part);
            case "remove":
                return this._handleRemove(part);
            default:
                return;
        }
    }

    private _handleEdit(part: PartDefn) {
        this.store?.editorGroup.addEditor(part);
    }

    private async _handleRemove(part: PartDefn) {
        if (!(await confirmDelete(part.name))) {
            return;
        }
        await this.store?.removePart(part);
    }
}
