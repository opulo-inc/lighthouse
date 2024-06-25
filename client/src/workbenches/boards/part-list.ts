/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlButton, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { projectStore, type BoardDefn, type BoardPartDefn, type PartDefn } from "@glimmer/stores/project";
import { WorkbenchItemActionEvent } from "../base";
import type { WorkbenchEditorStore } from "../base/controller";
import styles from "./part-list.styles";

import "./part-editor";

@element
export class GlBoardsWorkbenchPartList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @useStore()
    store?: WorkbenchEditorStore<BoardDefn> | null = null;

    private get _partDefns() {
        return this.store?.state.item.part_defns;
    }

    private _renderTable(body: unknown) {
        return html`<table class="is-full-width" @click=${this._handleTableClick}>
            <colgroup>
                <col class="column-ref" />
                <col class="column-value" />
                <col class="column-package" />
                <col class="column-part" />
                <col class="column-location" />
                <col class="column-side" />
                <col class="column-do-not-place" />
            </colgroup>
            <thead>
                <tr>
                    <th>Ref</th>
                    <td>Value</td>
                    <td>Package</td>
                    <td>Part</td>
                    <td>Location</td>
                    <td>Side</td>
                    <td align="center">DNP</td>
                    <td></td>
                </tr>
            </thead>
            <tbody>
                ${body}
            </tbody>
        </table>`;
    }

    private _renderPartsTable(part_defns: Record<string, BoardPartDefn>) {
        const body = Object.values(part_defns).map((item, n) => {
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
                        <gl-button name="edit" data-item-ulid=${item.ulid} action icon="edit"></gl-button>
                        <gl-button
                            name="remove"
                            data-item-ulid=${item.ulid}
                            action
                            variant="danger"
                            icon="delete"></gl-button>
                    </gl-button-group>
                </td>
            </tr>`;
        });

        return this._renderTable(body);
    }

    override render() {
        const { _partDefns } = this;
        if (!_partDefns) {
            return nothing;
        }

        return this._renderPartsTable(_partDefns);
    }

    private _handleTableClick(e: MouseEvent) {
        const target = e.composedPath().find((e) => {
            return e instanceof GlButton;
        }) as GlButton | null;

        const ulid = target?.dataset?.["itemUlid"];
        if (!ulid) {
            return;
        }

        const part = this._partDefns?.[ulid];
        if (!part) {
            return;
        }

        const action = target.name;

        this.dispatchEvent(new WorkbenchItemActionEvent<BoardPartDefn>(part, action));
    }
}
