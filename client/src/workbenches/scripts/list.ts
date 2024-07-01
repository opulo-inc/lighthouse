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
import { scriptsWorkbenchStore } from "./store";

@element
export class GlScriptsWorkbenchList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    @useStore()
    public store = scriptsWorkbenchStore;

    override render() {
        const { store } = this;

        const defns = store.getScripts();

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

    private _handleItemAction = makeItemActionHandler((id) => this.store.getScript(id), {
        edit: (part) => {
            this.store.editorGroup.addEditor(part);
        },
        remove: async (part) => {
            if (!(await confirmDelete(part.name))) {
                return;
            }
            await this.store.removeScript(part);
        },
    });
}
