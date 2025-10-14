/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { humanize } from "@glimmer/common/string";
import { useSelector } from "@glimmer/common/yrsa";
import { ButtonClickEvent, GlimmerElement, GlSwitch } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { css, element, html, nothing } from "@glimmer/lit";

import { store, type Store } from "./store";

import Formatters from "@glimmer/dogfood/common/formatters";
import "../../preflight/components/camera-preview";
import type { BoardSummary } from "../common/board-summary";
import { getAlignSummaryImage, type PlacementSummary } from "../common/placement-summary";
import extras from "../common/placement-summary-extras";

import "../review-feed";
import "../review-pick";

@element
export class DfFlight extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        tableStyles,
        css`
            :host {
                width: 100%;
                height: 100%;
            }

            table {
                table-layout: fixed;

                tr {
                    .progress-marker {
                        width: 6ch;
                    }

                    .nozzle {
                        width: 10ch;
                    }

                    .x,
                    .y,
                    .rotation {
                        width: 10ch;
                    }
                    .status {
                        width: 12ch;
                    }
                    .actions {
                        width: 20ch;
                    }
                }
            }

            .marker-icon {
                color: var(--color-cyan-700);
            }

            [data-placement-state="initial"] .state-icon {
                color: var(--color-slate-700);
            }
            [data-placement-state="placed"] .state-icon {
                color: var(--color-green-700);
            }
            [data-placement-state="cancelled"] .state-icon {
                color: var(--color-red-700);
            }
            [data-placement-state$="failed"] .state-icon {
                color: var(--color-orange-700);
            }
            [data-is-current] {
                --bg: var(--color-slate-200);
                --hover-bg: var(--color-slate-100);
            }

            .overview {
                width: 100%;
                height: 100%;
            }
        `,
    ];

    private busy = useSelector(
        this,
        store.select(({ busy }) => busy),
    );
    private review = useSelector(
        this,
        store.select(({ review }) => review),
    );
    private boards = useSelector(
        this,
        store.select(({ boards }) => boards),
    );
    private currentPlacement = useSelector(
        this,
        store.select(({ currentPlacement }) => currentPlacement()),
    );
    private placementCounts = useSelector(
        this,
        store.select(({ placementCounts }) => placementCounts()),
    );
    private runner = useSelector(
        this,
        store.select(({ runner_state, runner_paused_reason }) => ({
            state: runner_state,
            paused_reason: runner_paused_reason,
        })),
    );
    private pausePoints = useSelector(
        this,
        store.select(({ failed_pause_point, placement_pause_points, part_pause_points }) => ({
            failed_pause_point,
            placement_pause_points,
            part_pause_points,
        })),
    );

    protected override render(): unknown {
        const review = this.review.get();

        return review ? this._renderReview(review) : this._renderDashboard();
    }
    private _renderReview(review: NonNullable<Store["review"]>) {
        const reviewPart = {
            feed: html`<df-review-feed></df-review-feed>`,
            pick: html`<df-review-pick></df-review-pick>`,
            align: html`<df-review-align></df-review-align>`,
            place: html`place review`,
        }[review];

        return html`
            <gl-tab-group>
                <gl-workbench-layout>
                    <gl-workbench-header slot="header">
                        <span slot="title">Flight</span>
                        <gl-tabnav slot="tabs">
                            <gl-tabnav-item value="overview" disabled> Overview </gl-tabnav-item>
                            <gl-tabnav-item value="placements" disabled> Placements </gl-tabnav-item>
                            <gl-tabnav-item value="review" selected> Review </gl-tabnav-item>
                        </gl-tabnav>
                    </gl-workbench-header>
                    <gl-tab-panel name="review" active>
                        <gl-center grow>${reviewPart}</gl-center>
                    </gl-tab-panel>
                </gl-workbench-layout>
            </gl-tab-group>
        `;
    }

    private _renderDashboard() {
        const boards = this.boards.get();

        const overviewPart = this._renderOverview();
        const placementsPart = Object.values(boards).map(this._renderBoard.bind(this));

        return html`
            <gl-tab-group>
                <gl-workbench-layout>
                    <gl-workbench-header slot="header">
                        <span slot="title">Flight</span>
                        <gl-tabnav slot="tabs">
                            <gl-tabnav-item value="overview" selected> Overview </gl-tabnav-item>
                            <gl-tabnav-item value="placements"> Placements </gl-tabnav-item>
                            <gl-tabnav-item value="review" disabled> Review </gl-tabnav-item>
                        </gl-tabnav>
                    </gl-workbench-header>
                    <gl-tab-panel name="overview">${overviewPart}</gl-tab-panel>
                    <gl-tab-panel name="placements">${placementsPart}</gl-tab-panel>
                </gl-workbench-layout>
            </gl-tab-group>
        `;
    }

    private _renderOverview() {
        const busy = this.busy.get();

        const { state } = this.runner.get();
        const isPaused = state == "paused";
        const pausePoints = this.pausePoints.get();

        const placement = this.currentPlacement.get();
        const placementCounts = this.placementCounts.get();

        const { feedStatus, pickStatus, alignStatus, placeStatus, humanizedState } = extras(placement);

        const renderStatusBadge = (name: string, status: "before" | "during" | "failed" | "after") => {
            const { icon, variant, quiet } = {
                before: { icon: "pending", variant: "secondary", quiet: true },
                during: { icon: "progress_activity", variant: "accent" },
                failed: { icon: "warning", variant: "danger" },
                after: { icon: "check", variant: "success" },
            }[status];
            return html`<gl-button inert full-width icon=${icon} variant=${variant} ?quiet=${quiet}>
                ${name}
            </gl-button>`;
        };

        return html`
            <gl-stack horizontal class="overview" spacing="0">
                <gl-stack class="camera-preview-container" grow="1">
                    <df-camera-preview
                        show-bottom
                        show-vision
                        selected=${getAlignSummaryImage(placement?.align_result) ? "vision" : "bottom"}
                        show-crosshair>
                    </df-camera-preview>
                </gl-stack>
                <gl-stack padding="3 5">
                    <gl-field label="Controls">
                        <gl-icon slot="label-addons" spin ?hidden=${!busy}></gl-icon>
                        <gl-button-group>
                            <gl-button icon="cancel" variant="danger" @--button-click=${this._handleCancel}>
                                Cancel
                            </gl-button>
                            <gl-button icon="pause" ?disabled=${isPaused} @--button-click=${this._handlePause}>
                                Pause
                            </gl-button>
                            <gl-button icon="step" variant="accent" @--button-click=${this._handleStep}>
                                Step
                            </gl-button>
                            <gl-button
                                icon="resume"
                                variant="success"
                                ?disabled=${!isPaused}
                                @--button-click=${this._handleResume}>
                                Resume
                            </gl-button>
                        </gl-button-group>
                    </gl-field>
                    <gl-field label="Pause on error" control-layout="switch">
                        <gl-switch
                            variant="danger"
                            ?checked=${pausePoints.failed_pause_point}
                            @change=${this._handlePauseOnErrorChange}></gl-switch>
                    </gl-field>
                    <gl-field label="Progress">
                        <span slot="label-addons">${placementCounts.completed} / ${placementCounts.total}</span>
                        <gl-slider
                            readonly
                            min="0"
                            max=${placementCounts.total}
                            value=${placementCounts.completed}></gl-slider>
                    </gl-field>
                    <gl-field label="Board">
                        <gl-text-input readonly value=${placement?.board_name ?? ""}></gl-text-input>
                        <gl-button
                            icon="skip_next"
                            variant="danger"
                            ?disabled=${!isPaused}
                            quiet
                            @--button-click=${this._handleSkipCurrentBoard}
                            >Skip</gl-button
                        >
                    </gl-field>
                    <gl-field label="Placement">
                        <gl-text-input readonly value=${placement?.name ?? ""}></gl-text-input>
                        <gl-button
                            icon="skip_next"
                            variant="danger"
                            ?disabled=${!isPaused}
                            quiet
                            @--button-click=${this._handleSkipCurrentPlacement}
                            >Skip</gl-button
                        >
                    </gl-field>
                    <gl-field label="Status">
                        <span slot="label-addons">${humanizedState}</span>
                        <gl-stack horizontal class="placement-status-badges" grow="1">
                            ${renderStatusBadge("Feed", feedStatus)} ${renderStatusBadge("Pick", pickStatus)}
                            ${renderStatusBadge("Align", alignStatus)} ${renderStatusBadge("Place", placeStatus)}
                        </gl-stack>
                    </gl-field>
                    <gl-field label="Part">
                        <gl-text-input readonly value=${placement?.part_name ?? ""}></gl-text-input>
                    </gl-field>
                    <gl-field label="Nozzle">
                        <gl-text-input readonly value=${placement?.nozzle ?? ""}></gl-text-input>
                    </gl-field>
                    <gl-field label="Feeder">
                        <gl-text-input readonly value=${placement?.feeder_name ?? ""}></gl-text-input>
                    </gl-field>
                    <gl-field label="Location on board">
                        <label for="x">X</label>
                        <gl-text-input
                            name="x"
                            readonly
                            value=${Formatters.mm(placement?.board_xyr[0][0])}></gl-text-input>
                        <label for="y">Y</label>
                        <gl-text-input
                            name="y"
                            readonly
                            value=${Formatters.mm(placement?.board_xyr[0][1])}></gl-text-input>
                        <label for="r">R</label>
                        <gl-text-input
                            name="r"
                            readonly
                            value=${Formatters.angle(placement?.board_xyr[1])}></gl-text-input>
                    </gl-field>
                    <gl-field label="Location on machine">
                        <label for="x">X</label>
                        <gl-text-input
                            name="x"
                            readonly
                            value=${Formatters.mm(placement?.world_xyr[0][0])}></gl-text-input>
                        <label for="y">Y</label>
                        <gl-text-input
                            name="y"
                            readonly
                            value=${Formatters.mm(placement?.world_xyr[0][1])}></gl-text-input>
                        <label for="r">R</label>
                        <gl-text-input
                            name="r"
                            readonly
                            value=${Formatters.angle(placement?.world_xyr[1])}></gl-text-input>
                    </gl-field>
                </gl-stack>
            </gl-stack>
        `;
    }

    private async _handleCancel() {
        await store.get().cancel();
    }

    private async _handlePause() {
        await store.get().pause();
    }

    private async _handleStep() {
        await store.get().stepOnce();
    }

    private async _handleResume() {
        await store.get().resume();
    }

    private async _handlePauseOnErrorChange(e: InputEvent) {
        const checked = (e.target as GlSwitch).checked;
        await store.get().setFailedPausePoint(checked);
    }

    private async _handleSkipCurrentBoard() {
        const placement = this.currentPlacement.get();
        if (!placement) {
            return;
        }
        await store.get().skipBoard(placement.board_name);
    }

    private async _handleSkipCurrentPlacement() {
        const placement = this.currentPlacement.get();
        if (!placement) {
            return;
        }
        await store.get().skipPlacement(placement.board_name, placement.name);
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
                    <th class="nozzle" scope="rowgroup" colspan="1"></th>
                    <th class="x" scope="rowgroup" align="right">X</th>
                    <th class="y" scope="rowgroup" align="right">Y</th>
                    <th class="rotation" scope="rowgroup" align="right">Rotation</th>
                    <th class="status" scope="rowgroup" align="right">Status</th>
                    <th class="actions" scope="rowgroup" align="right"></th>
                </tr>
                <tr>
                    <td></td>
                    <td colspan="3">${board.name}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(y)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.angle(r)}°</code>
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
        const { placement_pause_points } = this.pausePoints.get();

        const rows = placements.map((placement, index) => {
            const { board_name, name, part_name, nozzle, state, world_xyr } = placement;
            const { feedStatus, pickStatus, alignStatus, isCancellable, isInProgress, humanizedState, getPausePoints } =
                extras(placement);
            const pausePoints = getPausePoints(placement_pause_points);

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
                        <code>${wX.toFixed(2)}</code>
                    </td>
                    <td align="right">
                        <code>${wY.toFixed(2)}</code>
                    </td>
                    <td align="right">
                        <code>${wR.toFixed(1)}°</code>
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
