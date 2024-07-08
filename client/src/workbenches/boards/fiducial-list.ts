/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing } from "@glimmer/lit";
import { confirmDelete, makeItemActionHandler, renderTable } from "../base";
import styles from "./fiducial-list.styles";
import { editorStore, openSubEditorWithPrompt, workbenchStore } from "./store";

@element
export class GlBoardsWorkbenchFiducialList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    private _fiducials = useSelector(
        this,
        editorStore.select(({ item }) => item?.fiducial_defns),
    );
    private _fiducialDefns = useSelector(
        this,
        workbenchStore.select(({ fiducialDefns }) => fiducialDefns),
    );

    override render() {
        const fiducials = this._fiducials.get();
        if (!fiducials) {
            return nothing;
        }
        const fiducialDefns = this._fiducialDefns.get();

        const body = Object.values(fiducials).map((item, n) => {
            const fidDefn = fiducialDefns[item.fiducial];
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

    private _itemActionHandler = makeItemActionHandler((id) => this._fiducials.get()?.[id], {
        edit: async (fiducial) => {
            await openSubEditorWithPrompt("fiducial", fiducial);
        },
        remove: async (fiducial) => {
            if (!(await confirmDelete(fiducial.reference))) {
                return;
            }
            return editorStore.get().removeFiducial(fiducial);
        },
    });
}
