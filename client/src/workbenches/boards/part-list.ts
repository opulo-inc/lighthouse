/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import type { ButtonClickEvent } from "@glimmer/elements/button/button.events";
import tableStyles from "@glimmer/elements/table/table.styles";
import { dotProperty, element, html, nothing, useStore } from "@glimmer/lit";
import { projectStore, type BoardPartDefn, type PartDefn } from "@glimmer/stores/project";
import { renderTable } from "../base/table";
import styles from "./part-list.styles";
import type { BoardsWorkbenchStore } from "./store";

@element
export class GlBoardsWorkbenchPartList extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @useStore()
    store?: BoardsWorkbenchStore;

    @dotProperty()
    parts?: Record<string, BoardPartDefn>;

    @dotProperty()
    editPart!: (part: BoardPartDefn) => void;

    @dotProperty()
    removePart!: (part: BoardPartDefn) => Promise<void>;

    override render() {
        const { parts } = this;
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

        return renderTable({
            headers: ["Ref", "Value", "Package", "Part", "Location", "Side", { text: "DNP", align: "center" }, ""],
            body,
            buttonClickHandler: this._handleItemActionButtonClick,
        });
    }

    private _handleItemActionButtonClick({ source: { name: action, dataset } }: ButtonClickEvent) {
        const ulid = dataset["itemUlid"];
        if (!ulid) {
            return;
        }

        const part = this.parts?.[ulid];
        if (!part) {
            return;
        }

        console.log("got", part, action, this.editPart, this.removePart);

        switch (action) {
            case "edit":
                return this.editPart(part);
            case "remove":
                return this.removePart(part);
            default:
                return;
        }
    }
}
