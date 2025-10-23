/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { humanize } from "@glimmer/common/string";
import { useSelector } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { ButtonClickEvent } from "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing } from "@glimmer/lit";

import type { BoardSummary } from "../common/board-summary";
import type { PlacementSummary } from "../common/placement-summary";
import extras from "../common/placement-summary-extras";
import { store } from "../flight/store";

import styles from "./placements-table.styles";

@element
export class DfFlightPlacementsTable extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    private boards = useSelector(
        this,
        store.select(({ boards }) => boards),
    );

    private pausePoints = useSelector(
        this,
        store.select(({ placement_pause_points }) => placement_pause_points),
    );

    override render() {
        const boards = this.boards.get();
        return html`${Object.values(boards).map((board) => this._renderBoard(board))}`;
    }

    private _renderBoard(board: BoardSummary) {
        const [[x, y], r] = board.world_xyr;

        const isCancellable = board.state == "not_started" || board.state == "in_progress";

        return html`<table class="is-full-width" @--button-click=${this._handleBoardTableAction}>
            <tbody>
                <tr>
                    <th class="progress-marker" scope="rowgroup"></th>
                    <th class="name" scope="rowgroup">Board</th>
                    <th class="empty" scope="rowgroup" colspan="1"></th>
                    <th class="empty" scope="rowgroup" colspan="1"></th>
                    <th class="empty" scope="rowgroup" colspan="1"></th>
                    <th class="x" scope="rowgroup" align="right">X</th>
                    <th class="y" scope="rowgroup" align="right">Y</th>
                    <th class="rotation" scope="rowgroup" align="right">Rotation</th>
                    <th class="status" scope="rowgroup" align="right">Status</th>
                    <th class="actions" scope="rowgroup" align="right"></th>
                </tr>
                <tr>
                    <td></td>
                    <td colspan="4">${board.name}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(y)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.degrees(r)}°</code>
                    </td>
                    <td align="right">${humanize(board.state)}</td>
                    <td align="right">
                        <gl-button
                            data-action="skip-board"
                            data-board-name="${board.name}"
                            name="skip_board"
                            action
                            toggle
                            variant="danger"
                            icon="cancel"
                            ?disabled=${!isCancellable}></gl-button>
                    </td>
                </tr>
            </tbody>
            ${this._renderPlacements(Object.values(board.placements))}
        </table>`;
    }

    private _renderPlacements(placements: PlacementSummary[]) {
        const placementPausePoints = this.pausePoints.get();

        const rows = placements.map((placement) => {
            const { board_name, name, part_name, nozzle, rotation_in_tape, state, world_xyr } = placement;
            const { feedStatus, pickStatus, alignStatus, isCancellable, isInProgress, humanizedState, getPausePoints } =
                extras(placement);

            const pausePoints = getPausePoints(placementPausePoints);

            const progressIcon = stateProgressIconMap[state];
            const [[wX, wY], wR] = world_xyr;

            return html`<tr class="placement" data-placement-state=${placement.state} ?data-is-in-progress=${isInProgress}>
                        <td class="progress-marker">
                            <gl-stack horizontal spacing="3" justify-content="end">
                                ${isInProgress ? html`<gl-icon class="marker-icon">arrow_forward</gl-icon>` : nothing}
                                <gl-icon class="state-icon">${progressIcon}</gl-icon>
                            </gl-stack>
                        </td>
                        <td>${name}</td>
                        <td>${part_name}</td>
                        <td>${nozzle}</td>
                        <td align="right">
                            <code>${Formatters.degrees(rotation_in_tape)}°</code>
                        </td>
                        <td align="right">
                            <code>${Formatters.mm(wX)}</code>
                        </td>
                        <td align="right">
                            <code>${Formatters.mm(wY)}</code>
                        </td>
                        <td align="right">
                            <code>${Formatters.degrees(wR)}°</code>
                        </td>
                        <td align="right">
                            ${humanizedState}
                        </td>
                        </td>
                        <td align="right">
                            <gl-button
                                data-action="set-pause-point"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                data-state-name="feed"
                                name="pause_after_feed"
                                icon="measuring_tape"
                                toggle
                                ?checked=${pausePoints.feed}
                                ?disabled=${feedStatus == "after"}></gl-button>
                            <gl-button
                                data-action="set-pause-point"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                data-state-name="pick"
                                name="pause_after_pick"
                                icon="colorize"
                                toggle
                                ?checked=${pausePoints.pick}
                                ?disabled=${pickStatus == "after"}></gl-button>
                            <gl-button
                                data-action="set-pause-point"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                data-state-name="align"
                                name="pause_after_align"
                                icon="grid_guides"
                                toggle
                                ?checked=${pausePoints.align}
                                ?disabled=${alignStatus == "after"}></gl-button>
                            <gl-button
                                data-action="skip-placement"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                name="skip"
                                variant="danger"
                                icon="cancel"
                                action
                                ?disabled=${!isCancellable}></gl-button>
                        </td>
                    </tr> `;
        });
        return html`
            <tbody>
                <tr>
                    <th class="progress-marker" scope="rowgroup"></th>
                    <th class="placement" scope="rowgroup">Placement</th>
                    <th class="part" scope="rowgroup">Part</th>
                    <th class="nozzle" scope="rowgroup">Nozzle</th>
                    <th class="rotation_in_tape" scope="rowgroup" align="right">Rotation in tape</th>
                    <th class="x" scope="rowgroup" align="right">X</th>
                    <th class="y" scope="rowgroup" align="right">Y</th>
                    <th class="rotation" scope="rowgroup" align="right">Rotation</th>
                    <th class="status" scope="rowgroup" align="right">Status</th>
                    <th class="actions" scope="rowgroup" align="right"></th>
                </tr>
                ${rows}
            </tbody>
        `;
    }

    private async _handleBoardTableAction({
        source: {
            dataset: { action, placementName, boardName, stateName },
            checked,
        },
    }: ButtonClickEvent) {
        switch (action) {
            case "set-pause-point":
                if (!placementName || !boardName || !stateName) return;
                return await store
                    .get()
                    .setPlacementPausePoint(boardName, placementName, stateName as "feed" | "pick" | "align", checked);
            case "skip-board":
                if (!boardName) return;
                return await store.get().skipBoard(boardName);
            case "skip-placement":
                if (!boardName || !placementName) return;
                return await store.get().skipPlacement(boardName, placementName);
        }
    }
}

const stateProgressIconMap = {
    initial: "pending",
    feeding: "progress_activity",
    fed: "progress_activity",
    feed_failed: "warning",
    picking: "progress_activity",
    pick_failed: "warning",
    picked: "progress_activity",
    aligning: "progress_activity",
    align_failed: "warning",
    aligned: "progress_activity",
    placing: "progress_activity",
    place_failed: "warning",
    placed: "check",
    discarding: "delete_sweep",
    discarded: "delete_sweep",
    cancelled: "cancel",
} as const;
