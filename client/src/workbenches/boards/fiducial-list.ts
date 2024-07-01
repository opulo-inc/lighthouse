/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { projectStore, type FiducialDefn } from "@glimmer/stores/project";
import { confirmDelete, confirmUnsavedChanges, makeItemActionHandler, renderTable } from "../base";
import styles from "./fiducial-list.styles";
import { boardsWorbenchStore } from "./store";

@element
export class GlBoardsWorkbenchFiducialList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @useStore()
    projectStore = projectStore;

    @useStore()
    store = boardsWorbenchStore;

    override render() {
        const fiducials = this.store.getBoardFiducialDefns();
        if (!fiducials) {
            return nothing;
        }

        const body = Object.values(fiducials).map((item, n) => {
            const fidDefn = this.projectStore.resolve<FiducialDefn>(item.fiducial);
            const fidName = fidDefn?.name ?? "None";
            const loc = item.location;
            return html`<tr>
                <td>${item.reference}</td>
                <td>${item.value}</td>
                <td>${item.package}</td>
                <td class="ref">${fidName}</td>
                <td><code>${loc.x}, ${loc.y}, ${loc.rotation}°</code></td>
                <td>${loc.side}</td>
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
            headers: ["Ref", "Value", "Package", "Fiducial", "Location", "Side", ""],
            body,
            buttonClickHandler: this._itemActionHandler,
        });
    }

    private _itemActionHandler = makeItemActionHandler((id) => this.store.getBoardFiducialDefns()?.[id], {
        edit: async (fiducial) => {
            await this.store.openBoardSideEditor("fiducial", fiducial, confirmUnsavedChanges);
        },
        remove: async (fiducial) => {
            if (!(await confirmDelete(fiducial.reference))) {
                return;
            }
            return this.store.removeBoardFiducial(fiducial);
        },
    });
}
