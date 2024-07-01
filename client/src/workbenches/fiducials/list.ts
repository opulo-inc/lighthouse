/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, useStore } from "@glimmer/lit";
import { confirmDelete, makeItemActionHandler, renderTable } from "../base";
import styles from "./list.styles";
import { fiducialsWorkbenchStore } from "./store";

@element
export class GlFiducialsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore()
    public store = fiducialsWorkbenchStore;

    override render() {
        const { store } = this;

        const defns = store.getFiducials();

        const body = Object.values(defns).map((fiducialDefn) => {
            const script = store.getFiducialScriptDefn(fiducialDefn.top_vision_script);

            return html`<tr>
                <td><strong>${fiducialDefn.name}</strong>${fiducialDefn.description}</td>
                <td>
                    <span class="ref">${script?.name ?? "None"}</span>
                </td>
                <td>
                    <gl-button-group spacing="2">
                        <gl-button name="edit" data-item-id=${fiducialDefn.ulid} action icon="edit"></gl-button>
                        <gl-button
                            name="remove"
                            data-item-id=${fiducialDefn.ulid}
                            action
                            variant="danger"
                            icon="delete"></gl-button>
                    </gl-button-group>
                </td>
            </tr>`;
        });

        return renderTable({
            headers: ["Name", "Vision", ""],
            body,
            buttonClickHandler: this._handleItemAction,
        });
    }

    private _handleItemAction = makeItemActionHandler((id) => this.store.getFiducial(id), {
        edit: (part) => {
            this.store.editorGroup.addEditor(part);
        },
        remove: async (part) => {
            if (!(await confirmDelete(part.name))) {
                return;
            }
            await this.store.removeFiducial(part);
        },
    });
}
