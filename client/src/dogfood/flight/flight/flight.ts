/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { GlimmerElement, GlSwitch } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing } from "@glimmer/lit";

import "../../preflight/components/camera-preview";
import { getAlignSummaryImage, type PlacementSummary } from "../common/placement-summary";
import extras, { type StepStatus } from "../common/placement-summary-extras";
import "../components/flight-layout";
import "../components/placements-table";
import "../review-feed";
import "../review-pick";

import styles from "./flight.styles";
import { store, type Store } from "./store";

@element
export class DfFlight extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    private busy = useSelector(
        this,
        store.select(({ busy }) => busy),
    );
    private review = useSelector(
        this,
        store.select(({ review }) => review),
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
        store.select(({ state: runner_state, paused_reason: runner_paused_reason }) => ({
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
                            <gl-tabnav-item value="monitor" disabled> Monitor </gl-tabnav-item>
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
        const monitorPart = this._renderMonitor();

        return html`
            <gl-tab-group>
                <gl-workbench-layout>
                    <gl-workbench-header slot="header">
                        <span slot="title">Flight</span>
                        <gl-tabnav slot="tabs">
                            <gl-tabnav-item value="monitor" selected> Monitor </gl-tabnav-item>
                            <gl-tabnav-item value="placements"> Placements </gl-tabnav-item>
                            <gl-tabnav-item value="review" disabled> Review </gl-tabnav-item>
                        </gl-tabnav>
                    </gl-workbench-header>
                    <gl-tab-panel name="monitor">
                        <df-flight-layout> ${monitorPart} ${this._renderFooter()} </df-flight-layout>
                    </gl-tab-panel>
                    <gl-tab-panel name="placements">
                        <df-flight-layout>
                            <df-flight-placements-table></df-flight-placements-table>
                            ${this._renderFooter()}
                        </df-flight-layout>
                    </gl-tab-panel>
                </gl-workbench-layout>
            </gl-tab-group>
        `;
    }

    private _renderFooter() {
        const busy = this.busy.get();

        const { state } = this.runner.get();
        const isCompleted = state == "completed";
        const isStopped = state == "stopped";
        const pausePoints = this.pausePoints.get();

        const canStep = state == "paused";
        const canResume = state == "paused";
        const canPause = state == "running";
        const showResume = state != "running";

        const busyIndicator = busy ? html`<gl-button slot="right" variant="ghost" loading inert></gl-button>` : nothing;

        if (isCompleted) {
            return html`<gl-button slot="left" variant="accent" @--button-click=${this._handleReturnToSetup}>
                    Return to Setup
                </gl-button>
                <gl-button slot="left" variant="accent" @--button-click=${this._handleReturnToPreflight}>
                    Return to Preflight
                </gl-button>
                <gl-button slot="right" inert variant="success" quiet>Completed</gl-button>`;
        } else if (isStopped) {
            return html`<gl-button slot="left" variant="accent" @--button-click=${this._handleReturnToSetup}>
                    Return to Setup
                </gl-button>
                <gl-button slot="left" variant="accent" @--button-click=${this._handleReturnToPreflight}>
                    Return to Preflight
                </gl-button>
                <gl-button slot="right" inert variant="danger" quiet>Stopped</gl-button>`;
        } else {
            return html`<gl-button slot="left" variant="ghost" @--button-click=${this._handleCancel}>
                    Cancel
                </gl-button>

                ${busyIndicator}

                <gl-field slot="right" label="Pause on error" control-layout="switch">
                    <gl-switch
                        variant="danger"
                        ?checked=${pausePoints.failed_pause_point}
                        @change=${this._handleFailedPausePointChange}></gl-switch>
                </gl-field>
                <gl-button
                    slot="right"
                    name="pause"
                    icon="pause"
                    ?disabled=${!canPause}
                    ?hidden=${showResume}
                    @--button-click=${this._handlePause}>
                    Pause
                </gl-button>
                <gl-button
                    slot="right"
                    name="resume"
                    icon="resume"
                    variant="success"
                    ?disabled=${!canResume}
                    ?hidden=${!showResume}
                    @--button-click=${this._handleResume}>
                    Resume
                </gl-button>
                <gl-button
                    slot="right"
                    trailing-icon="step"
                    variant="accent"
                    ?disabled=${!canStep}
                    @--button-click=${this._handleStepOnce}>
                    Step
                </gl-button>`;
        }
    }

    private _renderMonitor() {
        const { state } = this.runner.get();
        const isCompleted = state == "completed";
        const isStopped = state == "stopped";
        const placement = this.currentPlacement.get();
        const placementCounts = this.placementCounts.get();

        const { humanizedState } = extras(placement);

        const statusBadgePart = this._renderStatusBadges(placement, isStopped, isCompleted);

        return html`
            <df-camera-preview
                slot="camera"
                show-bottom
                show-vision
                selected=${getAlignSummaryImage(placement?.align_result) ? "vision" : "bottom"}
                show-crosshair>
            </df-camera-preview>

            <gl-panel slot="sidebar" title="Progress" icon="timelapse">
                <gl-stack>
                    <gl-field label="Placements">
                        <span slot="label-addons">${placementCounts.completed} / ${placementCounts.total}</span>
                        <gl-slider
                            readonly
                            min="0"
                            max=${placementCounts.total}
                            value=${placementCounts.completed}></gl-slider>
                    </gl-field>
                    <gl-field>
                        <gl-text-input readonly type="output" value=${placement?.board_name ?? ""}></gl-text-input>
                        <gl-text-input readonly type="output" value=${placement?.name ?? ""}></gl-text-input>
                    </gl-field>
                    <gl-field>
                        <gl-stack horizontal part="status-badges" grow="1"> ${statusBadgePart} </gl-stack>
                    </gl-field>
                </gl-stack>
            </gl-panel>

            <gl-panel slot="sidebar" title="Details" icon="search">
                <gl-stack>
                    <gl-field label="Board">
                        <gl-text-input readonly value=${placement?.board_name ?? ""}></gl-text-input>
                    </gl-field>
                    <gl-field label="Placement">
                        <gl-text-input readonly value=${placement?.name ?? ""}></gl-text-input>
                    </gl-field>
                    <gl-field label="Status">
                        <gl-text-input readonly value=${humanizedState}></gl-text-input>
                    </gl-field>
                    <gl-field label="Part">
                        <gl-text-input readonly value=${placement?.part_name ?? ""}></gl-text-input>
                    </gl-field>
                    <gl-field label="Nozzle">
                        <gl-text-input readonly value=${placement?.nozzle ?? ""}></gl-text-input>
                    </gl-field>
                    <gl-field label="Rotation in tape">
                        <gl-text-input
                            readonly
                            value=${Formatters.degrees(placement?.rotation_in_tape)}
                            suffix="°"></gl-text-input>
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
                            value=${Formatters.degrees(placement?.board_xyr[1])}
                            suffix="°"></gl-text-input>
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
                            value=${Formatters.degrees(placement?.world_xyr[1])}
                            suffix="°"></gl-text-input>
                    </gl-field>
                </gl-stack>
            </gl-panel>
        `;
    }

    private _renderStatusBadges(placement: PlacementSummary | null, isStopped: boolean, isCompleted: boolean) {
        if (!placement) {
            if (isStopped) {
                return html`${this._renderStatusBadge("Stopped", "failed")}`;
            }
            if (isCompleted) {
                return html`${this._renderStatusBadge("Completed", "after")}`;
            }
            return html`${this._renderStatusBadge("Preparing", "before")}`;
        }

        const { feedStatus, pickStatus, alignStatus, placeStatus } = extras(placement);

        return [
            html`${this._renderStatusBadge("Feed", feedStatus)}`,
            html`${this._renderStatusBadge("Pick", pickStatus)}`,
            html`${this._renderStatusBadge("Align", alignStatus)}`,
            html`${this._renderStatusBadge("Place", placeStatus)}`,
        ];
    }

    private _renderStatusBadge(name: string, status: StepStatus) {
        const { icon, variant, quiet, spin } = {
            not_started: { icon: "pending", variant: "secondary", quiet: true },
            before: { icon: "pending", variant: "accent", quiet: true },
            during: { icon: "progress_activity", variant: "accent", spin: true },
            failed: { icon: "warning", variant: "danger" },
            after: { icon: "check", variant: "success" },
        }[status];
        return html`<gl-badge variant=${variant} ?quiet=${quiet}>
            <gl-icon ?spin=${spin}>${spin ? "" : icon}</gl-icon>
            <span>${name}</span>
        </gl-badge>`;
    }

    private async _handleCancel() {
        await store.get().cancel();
    }

    private async _handlePause() {
        await store.get().pause();
    }

    private async _handleStepOnce() {
        await store.get().stepOnce();
    }

    private async _handleResume() {
        await store.get().resume();
    }

    private async _handleFailedPausePointChange(e: InputEvent) {
        const checked = (e.target as GlSwitch).checked;
        await store.get().setFailedPausePoint(checked);
    }

    private async _handleReturnToPreflight() {
        await store.get().returnToPreflight();
    }

    private async _handleReturnToSetup() {
        await store.get().returnToSetup();
    }
}
