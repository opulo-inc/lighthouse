/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { humanize } from "@glimmer/common/string";
import { watch } from "@glimmer/common/yrsa";
import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing } from "@glimmer/lit";
import "@glimmer/workbenches/base/workbench-layout";

import "../preflight/components/step-layout";
import { actions as appActions } from "../stores/app";

import styles from "./flight.styles";
import "./operator-align";
import "./operator-feed";
import "./operator-pick";
import "./placements-table";
import type { LastAction, NextAction, Outcome, PausedOn, Placement, RunnerState, State, TakeoverState } from "./schema";
import { actions, isBusy, selectors, store, type CurrentPlacementActions } from "./store";

@element
export class DfFlight extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles, styles];

    @watch(isBusy)
    accessor _isBusy!: boolean;

    @watch(store.leaves.state)
    accessor _state!: State;

    @watch(store.leaves.runner_state)
    accessor _runnerState!: RunnerState;

    @watch(selectors.takeoverScreen)
    accessor _takeoverScreen!: TakeoverState | null;

    @watch(store.leaves.pause_on_fail)
    accessor _pauseOnFail!: boolean;

    @watch(store.leaves.paused_on)
    accessor _pausedOn!: PausedOn | null;

    @watch(store.leaves.last_action)
    accessor _lastAction!: LastAction | null;

    @watch(store.leaves.next_action)
    accessor _nextAction!: NextAction | null;

    @watch(selectors.totalPlacementCount)
    accessor _totalPlacementsCount!: number;

    @watch(selectors.completedPlacementCount)
    accessor _completedPlacementsCount!: number;

    @watch(store.leaves.current_board)
    accessor _currentBoard!: string;

    @watch(store.leaves.current_placement)
    accessor _currentPlacement!: Placement | null;

    @watch(selectors.currentPlacementActions)
    accessor _currentPlacementActions!: CurrentPlacementActions;

    @watch(store.leaves.outcome)
    accessor _outcome!: Outcome | null;

    override render() {
        return html` <gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Flight</span>
            </gl-workbench-header>
            ${this._renderScreen()}
        </gl-workbench-layout>`;
    }

    private _renderScreen() {
        const { _takeoverScreen } = this;

        switch (_takeoverScreen) {
            case "feed":
                return html`<df-operator-feed></df-operator-feed>`;
            case "pick":
                return html`<df-operator-pick></df-operator-pick>`;
            case "align":
                return html`<df-operator-align></df-operator-align>`;
            default:
                return this._renderOverview();
        }
    }

    private _renderOverview() {
        return html`<df-step-layout>
            <df-flight-placements-table></df-flight-placements-table>
            ${this._renderMonitor()} ${this._renderFooterButtons()}
        </df-step-layout>`;
    }

    private _renderMonitor() {
        const {
            _lastAction,
            _nextAction,
            _completedPlacementsCount,
            _totalPlacementsCount,
            _currentBoard,
            _currentPlacement,
            _outcome,
            _runnerState,
        } = this;

        const _monitorControls = this._renderMonitorControls();

        const isRunning = _runnerState == "running";

        const humanRunnerState = _runnerState == "paused" ? "Step-by-step" : humanize(_runnerState);

        return html`<gl-panel label="Monitor" icon="timelapse" slot="sidebar" part="monitor">
            <gl-badge slot="actions" variant=${isRunning ? "accent" : "primary"} ?hidden=${!!_outcome}>
                ${humanRunnerState}
            </gl-badge>
            <gl-badge slot="actions" variant="success" ?hidden=${!_outcome}>Finished</gl-badge>
            <gl-stack>
                <gl-field label="Placements">
                    <span slot="label-addons">${_completedPlacementsCount} / ${_totalPlacementsCount}</span>
                    <gl-slider
                        part="progress-bar"
                        readonly
                        min="0"
                        max=${_totalPlacementsCount}
                        value=${_completedPlacementsCount}></gl-slider>
                </gl-field>
                ${_currentBoard || _currentPlacement
                    ? html`<gl-field label="Current">
                              <gl-text-input
                                  readonly
                                  type="output"
                                  value=${_currentBoard ?? "no board"}></gl-text-input>
                              ${_currentPlacement &&
                              html`<gl-text-input
                                  readonly
                                  type="output"
                                  value=${_currentPlacement.name ?? ""}></gl-text-input>`}
                          </gl-field>
                          <gl-field>
                              <gl-stack horizontal part="status-badges" grow="1">
                                  ${this._renderStatusBadges()}
                              </gl-stack>
                          </gl-field>`
                    : nothing}
                ${_lastAction && _lastAction.type != "done"
                    ? html`<gl-field label="Last action">
                          <gl-text-input readonly type="output" value=${_lastAction?.description ?? ""}></gl-text-input>
                      </gl-field>`
                    : nothing}
                ${!_outcome && _nextAction
                    ? html`<gl-field label="Next action">
                          <gl-text-input readonly type="output" value=${_nextAction?.description ?? ""}></gl-text-input>
                      </gl-field>`
                    : nothing}
                ${_outcome &&
                html`<gl-field label="Outcome">
                    <gl-text-input readonly type="output" value=${humanize(_outcome)}></gl-text-input>
                </gl-field>`}
                ${_monitorControls}
            </gl-stack>
        </gl-panel>`;
    }

    private _renderMonitorControls() {
        const {
            _state,
            _runnerState,
            _currentBoard,
            _currentPlacement,
            _currentPlacementActions: currentActions,
        } = this;

        if (_state == "done" || _state == "not_started") {
            return nothing;
        }

        const isPaused = _runnerState === "paused";

        const controls = [
            isPaused && currentActions.takeoverFeed
                ? html`<gl-button
                      name="takeover_feed"
                      variant="primary"
                      icon="person"
                      @--button-click=${actions.takeoverFeed}>
                      Takeover feed
                  </gl-button>`
                : null,
            isPaused && currentActions.takeoverPick
                ? html`<gl-button
                      name="takeover_pick"
                      variant="primary"
                      icon="person"
                      @--button-click=${actions.takeoverPick}>
                      Takeover pick
                  </gl-button>`
                : null,
            isPaused && currentActions.takeoverAlign
                ? html`<gl-button
                      name="takeover_align"
                      variant="primary"
                      icon="person"
                      @--button-click=${actions.takeoverAlign}>
                      Takeover align
                  </gl-button>`
                : null,
            isPaused && currentActions.retryAlign
                ? html`<gl-button
                      name="retry_align"
                      variant="accent"
                      quiet
                      icon="square_dot"
                      @--button-click=${actions.retryAlign}>
                      Retry align
                  </gl-button>`
                : null,
            isPaused && currentActions.retryPick
                ? html`<gl-button
                      name="retry_pick"
                      variant="accent"
                      quiet
                      icon="colorize"
                      @--button-click=${actions.retryPick}>
                      Retry pick
                  </gl-button>`
                : null,
            isPaused && currentActions.retryFeed
                ? html`<gl-button
                      name="retry_feed"
                      variant="accent"
                      quiet
                      icon="cookie"
                      @--button-click=${actions.retryFeed}>
                      Retry feed
                  </gl-button>`
                : null,
            _currentBoard
                ? html`<gl-button
                      name="cancel_board"
                      variant="danger"
                      icon="cancel"
                      quiet
                      @--button-click=${actions.cancelBoard}>
                      Cancel board ${_currentBoard}
                  </gl-button>`
                : null,
            currentActions.cancel
                ? html`<gl-button
                      name="cancel_placement"
                      variant="danger"
                      icon="cancel"
                      quiet
                      @--button-click=${actions.cancelPlacement}>
                      Cancel placement ${_currentPlacement?.name}
                  </gl-button>`
                : null,
        ].filter((c) => !!c);

        if (controls.length === 0) {
            return nothing;
        }

        return html`<gl-field label="Controls" part="monitor-controls">
            <gl-stack spacing="3"> ${controls} </gl-stack>
        </gl-field>`;
    }

    private _renderStatusBadges() {
        const state = this._currentPlacement?.state;
        const r = this._renderStatusBadge;
        const r4 = (feed: BadgeState, pick: BadgeState, align: BadgeState, place: BadgeState) => [
            r("feed", feed),
            r("pick", pick),
            r("align", align),
            r("place", place),
        ];
        switch (state) {
            case null:
            case undefined:
                return html`<gl-badge variant="secondary" quiet>no placement</gl-badge>`;
            case "not_started":
                return r4("none", "none", "none", "none");
            case "started":
                return r4("next", "none", "none", "none");
            case "feeding":
                return r4("busy", "none", "none", "none");
            case "feed_failed":
                return r4("failed", "none", "none", "none");
            case "operator_feed":
                return r("operator feed", "special");
            case "fed":
                return r4("done", "next", "none", "none");
            case "picking":
                return r4("done", "busy", "none", "none");
            case "pick_failed":
                return r4("done", "failed", "none", "none");
            case "operator_pick":
                return r("operator pick", "special");
            case "picked":
                return r4("done", "done", "next", "none");
            case "aligning":
                return r4("done", "done", "busy", "none");
            case "align_failed":
                return r4("done", "done", "failed", "none");
            case "operator_align":
                return r("operator align", "special");
            case "aligned":
                return r4("done", "done", "done", "next");
            case "placing":
                return r4("done", "done", "done", "busy");
            case "placed":
                return r4("done", "done", "done", "done");
            case "discarding":
                return r("discarding", "failed_busy");
            case "discarded":
                return r("discarded", "failed");
            case "done":
                return r("done", "done");
        }
    }

    private _renderStatusBadge(name: string, status: BadgeState) {
        const { icon, variant, quiet, spin } = {
            none: { icon: "pending", variant: "secondary", quiet: true },
            next: { icon: "pending", variant: "accent", quiet: true },
            busy: { icon: "progress_activity", variant: "accent", spin: true },
            failed: { icon: "warning", variant: "danger" },
            failed_busy: { icon: "warning", variant: "danger", spin: true },
            done: { icon: "check", variant: "success" },
            special: { icon: "help", variant: "primary" },
        }[status];
        return html`<gl-badge variant=${variant} ?quiet=${quiet}>
            <gl-icon ?spin=${spin}>${spin ? "" : icon}</gl-icon>
            <span>${name}</span>
        </gl-badge>`;
    }

    private *_renderFooterButtons() {
        const { _state, _runnerState, _isBusy, _pauseOnFail } = this;

        yield html`<gl-button slot="left" name="cancel" variant="ghost" @--button-click=${actions.cancel}>
            Cancel
        </gl-button>`;

        if (_isBusy) {
            yield html`<gl-icon slot="right" spin></gl-icon>`;
        }

        if (_state === "done") {
            yield html` <gl-button
                    slot="right"
                    variant="secondary"
                    icon="exit_to_app"
                    @--button-click=${appActions.exitFlight}>
                    Exit
                </gl-button>
                <gl-button
                    slot="right"
                    variant="primary"
                    trailing-icon="replay"
                    @--button-click=${appActions.restartFlight}>
                    Restart
                </gl-button>`;
            return;
        }

        yield html`<gl-button
            slot="right"
            name="pause"
            variant="ghost"
            icon="close"
            checked-icon="check"
            toggle
            ?checked=${_pauseOnFail}
            @--button-click=${this._handlePauseOnFailToggle}>
            Pause on error
        </gl-button>`;

        switch (_runnerState) {
            case "initial":
            case "starting":
            case "resuming":
            case "pausing":
            case "stopping":
                yield html`<gl-button slot="right" quiet inert> ${humanize(_runnerState)} </gl-button>`;
                break;
            case "running":
                yield html`<gl-button
                    slot="right"
                    name="pause"
                    variant="primary"
                    icon="pause"
                    @--button-click=${actions.pause}>
                    Pause
                </gl-button>`;
                break;
            case "paused":
                yield html`<gl-button
                    slot="right"
                    name="resume"
                    variant="success"
                    trailing-icon="resume"
                    @--button-click=${actions.resume}
                    ?disabled=${_isBusy}>
                    Resume
                </gl-button>`;
                yield html`<gl-button
                    slot="right"
                    name="advance"
                    variant="primary"
                    trailing-icon="step"
                    @--button-click=${actions.advance}
                    ?disabled=${_isBusy}>
                    Advance
                </gl-button>`;
                break;
            case "errored":
                yield html`<gl-button slot="right" variant="danger" quiet inert>Errored</gl-button>`;
                break;
            case "stopped":
                yield html`<gl-button slot="right" variant="ghost" quiet inert>Stopped</gl-button>`;
                break;
        }
    }

    private async _handlePauseOnFailToggle({ source: { checked } }: ButtonClickEvent) {
        await actions.setPauseOnFail(checked);
    }
}

type BadgeState = "none" | "next" | "busy" | "failed" | "failed_busy" | "done" | "special";
