/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { projectStore, type PartDefn } from "@glimmer/stores/project";
import { confirmDelete, confirmUnsavedChanges, makeItemActionHandler, renderTable } from "../base";
import styles from "./part-list.styles";
import type { BoardsWorkbenchStore } from "./store";

@element
export class GlBoardsWorkbenchPartList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @useStore()
    store?: BoardsWorkbenchStore;

    override render() {
        const parts = this.store?.getBoardPartDefns();
        if (!parts) {
            return nothing;
        }

        const body = Object.values(parts).map((item, n) => {
            const partDefn = projectStore.resolve<PartDefn>(item.part);
            const partName = partDefn?.name ?? "None";
            const loc = item.location;
            return html`<tr>
                <td>${item.reference}</td>
                <td>${item.value}</td>
                <td>${item.package}</td>
                <td class="ref">${partName}</td>
                <td><code>${loc.x}, ${loc.y}, ${loc.rotation}°</code></td>
                <td>${loc.side}</td>
                <td align="center"><gl-icon>${item.do_not_place ? "check" : "check_indeterminate_small"}</gl-icon></td>
                <td align="right">
                    <gl-button-group spacing="2">
                        <gl-button name="edit" data-item-id=${item.ulid} action icon="edit"></gl-button>
                        <gl-button
                            name="remove"
                            data-item-id=${item.ulid}
                            action
                            variant="danger"
                            icon="delete"></gl-button>
                    </gl-button-group>
                </td>
            </tr>`;
        });

        return renderTable({
            headers: ["Ref", "Value", "Package", "Part", "Location", "Side", { text: "DNP", align: "center" }, ""],
            body,
            buttonClickHandler: this._itemActionHandler,
        });
    }

    private _itemActionHandler = makeItemActionHandler((id) => this.store?.getBoardPartDefns()?.[id], {
        edit: async (part) => {
            await this.store?.openBoardSideEditor("part", part, confirmUnsavedChanges);
        },
        remove: async (part) => {
            if (!(await confirmDelete(part.reference))) {
                return;
            }
            return this.store?.removeBoardPart(part);
        },
    });
}
