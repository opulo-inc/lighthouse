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
import { element, html, nothing } from "@glimmer/lit";

import { selectors, store } from "./store";

import styles from "./placements-table.styles";
import type { Board, PausePoint, Placement } from "./schema";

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
        return html`${Object.values(_boards).map((board) => this._renderBoard(board))}`;
    }

    private _renderBoard({
        name,
        world_position: [x, y],
        world_rotation: r,
        is_cancellable,
        is_skippable,
        state,
        outcome,
        placements,
    }: Board) {
        const humanState = outcome ? humanize(outcome) : humanize(state);

        return html`<table class="is-full-width" @--button-click=${this._handleBoardTableAction}>
            <tbody>
                <tr>
                    <th class="progress-marker" scope="rowgroup"></th>
                    <th class="name" scope="rowgroup">Board</th>
                    <th class="empty" scope="rowgroup" colspan="1"></th>
                    <th class="empty" scope="rowgroup" colspan="1"></th>
                    <th class="empty" scope="rowgroup" colspan="1" align="right"></th>
                    <th class="x" scope="rowgroup" align="right">X</th>
                    <th class="y" scope="rowgroup" align="right">Y</th>
                    <th class="rotation" scope="rowgroup" align="right">Rotation</th>
                    <th class="status" scope="rowgroup" align="right">Status</th>
                    <th class="actions" scope="rowgroup" align="right"></th>
                </tr>
                <tr>
                    <td></td>
                    <td colspan="4">${name}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(y)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.degrees(r)}°</code>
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
            ${this._renderPlacements(Object.values(placements))}
        </table>`;
    }

    private _renderPlacements(placements: Placement[]) {
        const { _placementsPausePoints: _placementPausePoints, _currentPlacement, _currentBoard } = this;

        const rows = placements.map((placement) => {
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

            let stateIcon = "question_mark";
            const humanState = outcome ? humanize(outcome) : humanize(state);

            switch (outcome) {
                case "cancelled":
                    stateIcon = "cancel";
                    break;
                case "failed":
                    stateIcon = "warning";
                    break;
                case "placed":
                    stateIcon = "check";
                    break;
                default:
                    stateIcon = "spin";
                    switch (state) {
                        case "not_started":
                            stateIcon = "check_indeterminate_small";
                            break;

                        default:
                            break;
                    }
                    break;
            }

            const canPauseAtFeed = feed_result == null;
            const canPauseAtPick = pick_result == null;
            const canPauseAtAlign = align_result == null;

            const pausePoints = {
                fed: !!_placementPausePoints[`${board_name}:${name}:fed`],
                picked: !!_placementPausePoints[`${board_name}:${name}:picked`],
                aligned: !!_placementPausePoints[`${board_name}:${name}:aligned`],
            };

            return html`<tr class="placement" data-placement-state=${state} data-placement-outcome=${outcome ?? ""} ?data-is-current=${isCurrent}>
                        <td class="progress-marker">
                            <gl-stack horizontal spacing="3" justify-content="end">
                                ${isCurrent ? html`<gl-icon class="marker-icon">arrow_forward</gl-icon>` : nothing}
                                ${stateIcon === "spin" ? html`<gl-icon class="state-icon" spin></gl-icon>` : html`<gl-icon class="state-icon">${stateIcon}</gl-icon>`}
                            </gl-stack>
                        </td>
                        <td>${name}</td>
                        <td>${part}</td>
                        <td align="right">${nozzle}</td>
                        <td align="right">
                            <code>${Formatters.degrees(rotation_in_tape)}°</code>
                        </td>
                        <td align="right">
                            <code>${Formatters.mm(x)}</code>
                        </td>
                        <td align="right">
                            <code>${Formatters.mm(y)}</code>
                        </td>
                        <td align="right">
                            <code>${Formatters.degrees(world_rotation)}°</code>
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
                                ?disabled=${!canPauseAtFeed}
                                ?checked=${pausePoints.fed}></gl-button>
                            <gl-button
                                data-action="set-pause-point"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                data-state-name="pick"
                                name="pause_after_pick"
                                icon="colorize"
                                toggle
                                ?disabled=${!canPauseAtPick}
                                ?checked=${pausePoints.picked}></gl-button>
                            <gl-button
                                data-action="set-pause-point"
                                data-board-name="${board_name}"
                                data-placement-name="${name}"
                                data-state-name="align"
                                name="pause_after_align"
                                icon="square_dot"
                                toggle
                                ?disabled=${!canPauseAtAlign}
                                ?checked=${pausePoints.aligned}></gl-button>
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
                    <th class="progress-marker" scope="rowgroup"></th>
                    <th class="placement" scope="rowgroup">Placement</th>
                    <th class="part" scope="rowgroup">Part</th>
                    <th class="nozzle" scope="rowgroup" align="right">Nozzle</th>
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
