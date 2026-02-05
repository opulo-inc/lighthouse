/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { humanize } from "@glimmer/common/string";
import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { ButtonClickEvent } from "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";

import { selectors, store } from "./store";

import styles from "./placements-table.styles";
import type {
    Board,
    BoardOutcome,
    BoardState,
    PausePoint,
    Placement,
    PlacementOutcome,
    PlacementState,
} from "./schema";

@element
export class DfFlightPlacementsTable extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @watch(store.leaves.boards)
    accessor _boards!: Board[];

    @watch(store.leaves.current_board)
    accessor _currentBoard!: string | null;

    @watch(store.leaves.current_placement)
    accessor _currentPlacement!: string | null;

    @watch(selectors.placementsPausePoints)
    accessor _placementsPausePoints!: Record<string, PausePoint>;

    override render() {
        const { _boards } = this;
        return html` <div class="table-scroll-x">
            <table class="is-full-width has-fitted-columns" @--button-click=${this._handleBoardTableAction}>
                <caption>
                    Boards
                </caption>
                ${_boards.map((board, index) => this._renderBoard(board, index))}
            </table>
        </div>`;
    }

    private _renderBoard(
        {
            name,
            world_position: [x, y],
            world_rotation: rotation,
            is_cancellable,
            is_skippable,
            state,
            outcome,
            placements,
        }: Board,
        index: number,
    ) {
        const humanState = outcome ? humanize(outcome) : humanize(state);

        const { _currentBoard, _currentPlacement } = this;
        const isCurrent = _currentBoard === name && !_currentPlacement;

        return html`<tbody>
                <tr>
                    <th scope="rowgroup" class="index">#</th>
                    <th scope="rowgroup" class="progress-marker"></th>
                    <th scope="rowgroup" class="grow name">Board</th>
                    <th scope="rowgroup"></th>
                    <th scope="rowgroup"></th>
                    <th scope="rowgroup"></th>
                    <th scope="rowgroup" class="position" align="right">Position</th>
                    <th scope="rowgroup" class="status" align="right">Status</th>
                    <th scope="rowgroup" class="actions" align="right"></th>
                </tr>
                <tr data-board-state=${state} data-board-outcome=${outcome ?? ""} ?data-is-current=${isCurrent}>
                    <td class="index">${index + 1}</td>
                    <td class="progress-marker">${this._renderStateIcon(state, outcome)}</td>
                    <td class="grow name">${name}</td>
                    <td></td>
                    <td></td>
                    <td></td>
                    <td align="right">
                        ${Formatters.mm(x)}, ${Formatters.mm(y)} mm, ${Formatters.degrees(rotation)} °
                    </td>
                    <td align="right">${humanState}</td>
                    <td align="right">
                        <gl-button
                            data-action="skip-board"
                            data-board-name="${name}"
                            name="skip_board"
                            variant="danger"
                            icon="block"
                            action
                            ?hidden=${!is_skippable}></gl-button>
                        <gl-button
                            data-action="cancel-board"
                            data-board-name="${name}"
                            name="cancel_board"
                            variant="danger"
                            icon="cancel"
                            action
                            ?hidden=${!is_cancellable}></gl-button>
                        <gl-button
                            name="placeholder"
                            icon="cancel"
                            action
                            disabled
                            variant="ghost"
                            ?hidden=${is_cancellable || is_skippable}></gl-button>
                    </td>
                </tr>
            </tbody>
            ${this._renderPlacements(Object.values(placements))}`;
    }

    private _renderStateIcon(state: BoardState | PlacementState, outcome: BoardOutcome | PlacementOutcome | null) {
        const stateIcon =
            {
                cancelled: "cancel",
                failed: "warning",
                placed: "check",
                completed: "check",
                partially_completed: "warning",
                not_started: "check_indeterminate_small",
                in_progress: "downloading",
                skipped: "block",
            }[(outcome ?? state) as string] ?? "spin";
        return stateIcon === "spin"
            ? html`<gl-icon class="state-icon" spin></gl-icon>`
            : html`<gl-icon class="state-icon">${stateIcon}</gl-icon>`;
    }

    private _renderPlacements(placements: Placement[]) {
        const { _placementsPausePoints: _placementPausePoints, _currentPlacement, _currentBoard } = this;

        const rows = placements.map((placement, index) => {
            const {
                board_name,
                name,
                nozzle,
                part,
                rotation_in_tape,
                state,
                outcome,
                feed_result,
                pick_result,
                align_result,
                world_position: [x, y],
                world_rotation,
                is_cancellable,
                is_skippable,
            } = placement;

            const isCurrent = _currentBoard === board_name && _currentPlacement === name;
            const humanState = outcome ? humanize(outcome) : humanize(state);

            const possiblePauses = {
                fed: !outcome && !feed_result,
                picked: !outcome && !pick_result,
                aligned: !outcome && !align_result,
            };

            const enabledPauses = {
                fed: !!_placementPausePoints[`${board_name}:${name}:fed`],
                picked: !!_placementPausePoints[`${board_name}:${name}:picked`],
                aligned: !!_placementPausePoints[`${board_name}:${name}:aligned`],
            };

            return html`<tr class="placement" data-placement-state=${state} data-placement-outcome=${outcome ?? ""} ?data-is-current=${isCurrent}>
                        <td>${index + 1}</td>
                        <td class="progress-marker">
                            ${this._renderStateIcon(state, outcome)}
                        </td>
                        <td class="grow">${name}</td>
                        <td>${part}</td>
                        <td align="right">${nozzle}</td>
                        <td align="right">
                            <code>${Formatters.degrees(rotation_in_tape)}°</code>
                        </td>
                        <td align="right">
                            ${Formatters.mm(x)}, ${Formatters.mm(y)} mm, ${Formatters.degrees(world_rotation)}°
                        </td>
                        <td align="right">
                            ${humanState}
                        </td>
                        </td>
                        <td align="right">
                            <gl-button
                                data-action="set-pause-point"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                data-state-name="feed"
                                name="pause_after_feed"
                                icon="cookie"
                                toggle
                                ?disabled=${!possiblePauses.fed}
                                ?checked=${enabledPauses.fed}></gl-button>
                            <gl-button
                                data-action="set-pause-point"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                data-state-name="pick"
                                name="pause_after_pick"
                                icon="colorize"
                                toggle
                                ?disabled=${!possiblePauses.picked}
                                ?checked=${enabledPauses.picked}></gl-button>
                            <gl-button
                                data-action="set-pause-point"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                data-state-name="align"
                                name="pause_after_align"
                                icon="square_dot"
                                toggle
                                ?disabled=${!possiblePauses.aligned}
                                ?checked=${enabledPauses.aligned}></gl-button>
                            <gl-button
                                data-action="skip-placement"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                name="skip"
                                variant="danger"
                                icon="block"
                                action
                                ?hidden=${!is_skippable}></gl-button>
                            <gl-button
                                data-action="cancel-placement"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                name="skip"
                                variant="danger"
                                icon="cancel"
                                action
                                ?hidden=${!is_cancellable}></gl-button>
                            <gl-button
                                name="placeholder"
                                icon="cancel"
                                action
                                disabled
                                variant="ghost"
                                ?hidden=${is_cancellable || is_skippable}></gl-button>
                        </td>
                    </tr> `;
        });
        return html`
            <tbody>
                <tr>
                    <th scope="rowgroup" class="index">#</th>
                    <th scope="rowgroup" class="progress-marker"></th>
                    <th scope="rowgroup" class="grow name">Placement</th>
                    <th scope="rowgroup" class="part">Part</th>
                    <th scope="rowgroup" class="nozzle" align="right">Nozzle</th>
                    <th scope="rowgroup" class="rotation_in_tape" align="right">Rotation in tape</th>
                    <th scope="rowgroup" class="position" align="right">Position</th>
                    <th scope="rowgroup" class="status" align="right">Status</th>
                    <th scope="rowgroup" class="actions" align="right"></th>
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
        // switch (action) {
        //     case "set-pause-point":
        //         if (!placementName || !boardName || !stateName) return;
        //         return await store
        //             .get()
        //             .setPlacementPausePoint(boardName, placementName, stateName as "feed" | "pick" | "align", checked);
        //     case "skip-board":
        //         if (!boardName) return;
        //         return await store.get().skipBoard(boardName);
        //     case "skip-placement":
        //         if (!boardName || !placementName) return;
        //         return await store.get().skipPlacement(boardName, placementName);
        // }
    }
}
