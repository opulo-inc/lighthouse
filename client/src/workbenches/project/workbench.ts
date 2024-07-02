/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, useStore } from "@glimmer/lit";
import { projectStore } from "@glimmer/stores/project";
import { renderTable } from "../base";
import styles from "./workbench.styles";

import "../base/workbench-header";
import "../base/workbench-layout";

@element
export class GlProjectWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @useStore()
    public store = projectStore;

    override render() {
        const project = this.store.state;
        const boards = project.boards;

        const boardsEl = Object.values(boards).map((normBoard) => {
            const board = this.store.denormalizeBoard(normBoard);
            if (!board) {
                return null;
            }

            const placementTable = renderTable({
                headers: ["Ref", "Value", "Part", "Location", "Enabled"],
                body: board.parts.map((part) => {
                    return html`<tr>
                        <td>${part.reference}</td>
                        <td>${part.value}</td>
                        <td class="ref">${part.name}</td>
                        <td><code>${part.location.x}, ${part.location.y}, ${part.location.rotation}°</code></td>
                        <td>
                            <gl-button
                                toggle
                                icon="check_box_outline_blank"
                                checked-icon="check"
                                ?checked=${part.enabled}></gl-button>
                        </td>
                    </tr>`;
                }),
            });

            return html`<gl-panel>
                <div slot="title">${board.name}</div>
                <gl-stack horizontal spacing="1" slot="actions">
                    <gl-button action icon="delete" variant="danger"></gl-button>
                    <gl-switch name="enabled" value=${board.enabled}></gl-switch>
                </gl-stack>
                <form>
                    <gl-stack>
                        <gl-field-group>
                            <gl-text-field
                                name="location.x"
                                label="X"
                                type="number"
                                step="0.0001"
                                unit="mm"
                                required
                                value=${board.location.x}></gl-text-field>
                            <span>x</span>
                            <gl-text-field
                                name="location.y"
                                label="Y"
                                type="number"
                                step="0.0001"
                                unit="mm"
                                required
                                value=${board.location.y}></gl-text-field>
                            <span>x</span>
                            <gl-text-field
                                name="location.rotation"
                                label="Rotation"
                                type="number"
                                step="0.0001"
                                unit="°"
                                required
                                value=${board.location.rotation}></gl-text-field>
                        </gl-field-group>
                        <div>
                            <label>Part placements</label>
                            ${placementTable}
                        </div>
                    </gl-stack>
                </form>
            </gl-panel>`;
        });

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <div slot="title">Project</div>
            </gl-workbench-header>
            <gl-stack grow="1" padding="3">${boardsEl}</gl-stack>
        </gl-workbench-layout>`;
    }
}
