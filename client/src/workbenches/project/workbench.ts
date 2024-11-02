/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { classMap, element, html } from "@glimmer/lit";
import { projectStore } from "@glimmer/stores/project";
import { denormalizeBoard } from "@glimmer/stores/project/denormalize";
import { renderTable } from "../base";
import styles from "./workbench.styles";

import { useStore } from "@glimmer/common/yrsa";
import "../base/workbench-header";
import "../base/workbench-layout";

// TODO: Find a better home for this.
type NormalizedBoard = NonNullable<ReturnType<typeof denormalizeBoard>>;

@element
export class GlProjectWorkbench extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    private _store = useStore(this, projectStore);

    override render() {
        const state = this._store.get();
        const { boards } = state;

        // TODO: Move this into the store
        const normalizedBoards: NormalizedBoard[] = Object.values(boards)
            .map((normBoard) => denormalizeBoard(this._store.get(), normBoard))
            .filter((x) => x != null);

        const boardsAsPanels = this._renderBoardsAsPanels(normalizedBoards);

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <div slot="title">Project</div>
            </gl-workbench-header>
            <gl-stack grow="1" padding="3" spacing="2">${boardsAsPanels}</gl-stack>
        </gl-workbench-layout>`;
    }

    private _renderBoardsAsPanels(boards: NormalizedBoard[]) {
        return boards.map((board) => {
            return this._renderBoardPanel(board);
        });
    }

    private _renderPlacementsTable(board: NormalizedBoard) {
        // TODO: this should be in the actual board model.
        const boardSide = "back";

        return renderTable({
            headers: [
                "#",
                "Ref",
                "Value",
                "Package",
                "Part",
                "Location",
                "Side",
                { text: "DNP", align: "center" },
                { text: "Enabled", align: "right" },
                { text: "Status", align: "right" },
            ],
            body: board.parts.map((part, index) => {
                const isOnCurrentSide = boardSide === part.location.side;
                const isActive = part.enabled && isOnCurrentSide;
                return html`<tr
                    class=${classMap({ placement: true, "status-active": isActive, "status-inactive": !isActive })}>
                    <td>${index + 1}</td>
                    <td>${part.reference}</td>
                    <td>${part.value}</td>
                    <td>${part.package}</td>
                    <td class="ref">${part.name}</td>
                    <td><code>${part.location.x}, ${part.location.y}, ${part.location.rotation}°</code></td>
                    <td>${part.location.side}</td>
                    <td align="center">
                        <gl-icon>${part.do_not_place ? "check" : "check_indeterminate_small"}</gl-icon>
                    </td>
                    <td align="right">
                        <gl-button
                            toggle
                            icon="check_box_outline_blank"
                            checked-icon="check"
                            variant="${isOnCurrentSide ? "primary" : "secondary"}"
                            ?checked=${part.enabled}></gl-button>
                    </td>
                    <td><gl-icon>${isActive ? "check_circle" : "hide_source"}</gl-icon></td>
                </tr> `;
            }),
        });
    }

    private _renderBoardPanel(board: NormalizedBoard) {
        const placementTable = this._renderPlacementsTable(board);

        return html`<gl-panel class="board">
            <div slot="title">${board.name}</div>
            <gl-stack horizontal spacing="1" slot="actions"> </gl-stack>
            <form>
                <gl-stack horizontal>
                    <gl-stack class="board-properties" shrink="0">
                        <gl-field label="Enabled">
                            <gl-switch ?checked=${board.enabled}></gl-switch>
                        </gl-field>
                        <!-- TODO: Support this kind of form control directly -->
                        <gl-stack horizontal align-items="center" justify-content="space-between">
                            <label>Side</label>
                            <gl-button-group split>
                                <gl-button variant="secondary">Back</gl-button>
                                <gl-button>Front</gl-button>
                            </gl-button-group>
                        </gl-stack>

                        <gl-field label="X">
                            <gl-text-input
                                name="location.x"
                                type="number"
                                step="0.0001"
                                unit="mm"
                                required
                                value=${board.location.x}></gl-text-input>
                        </gl-field>
                        <gl-field label="Y">
                            <gl-text-input
                                name="location.y"
                                type="number"
                                step="0.0001"
                                unit="mm"
                                required
                                value=${board.location.y}></gl-text-input>
                        </gl-field>
                        <gl-field label="Rotation">
                            <gl-text-input
                                name="location.rotation"
                                type="number"
                                step="0.0001"
                                unit="°"
                                required
                                value=${board.location.rotation}></gl-text-input>
                        </gl-field>
                        <gl-button-group align="right">
                            <gl-button icon="delete" variant="danger"></gl-button>
                            <gl-button icon="content_copy"></gl-button>
                        </gl-button-group>
                    </gl-stack>
                    <gl-stack grow="1">
                        <label>Part placements</label>
                        ${placementTable}
                    </gl-stack>
                </gl-stack>
            </form>
        </gl-panel>`;
    }
}
