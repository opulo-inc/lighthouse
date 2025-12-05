/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";

import { store, type StepRecord } from "./store";
import styles from "./styles";

import "../check-board";
import "../check-board-fiducial";
import "../check-boards";
import "../check-bottom-camera";
import "../check-feeder";
import "../check-feeders";
import "../check-mechanical-home";
import "../check-primary-nozzle";
import "../check-secondary-nozzle";
import "../check-visual-home";
import "../review-preflight";

@element
export class DfPreflight extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @watch(store.leaves.current_step)
    accessor _currentStep!: string | null;

    @watch(store.leaves.steps)
    accessor _steps!: StepRecord[];

    override render() {
        const { _currentStep, _steps } = this;

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Preflight</span>
            </gl-workbench-header>
            <gl-sidenav slot="nav"> ${_steps.map((step) => this._renderSideNavItem(step))} </gl-sidenav>
            <main>${this._renderMain(_currentStep)}</main>
        </gl-workbench-layout>`;
    }

    private _renderSideNavItem({ state, name }: StepRecord) {
        const title =
            {
                check_mechanical_home: "Mechanical home",
                check_visual_home: "Visual home",
                check_primary_nozzle: "Primary nozzle",
                check_bottom_camera: "Bottom camera",
                check_secondary_nozzle: "Secondary nozzle",
                check_feeders: "Feeders",
                check_boards: "Boards",
                review: "Review",
            }[name] ?? name;

        const icon = {
            not_started: "check_box_outline_blank",
            completed: "check_box",
            in_progress: "check_indeterminate_small",
            skipped: "fast_forward",
        }[state];

        const inProgress = state == "in_progress";

        return html`<gl-sidenav-item inert icon=${icon} ?selected=${inProgress}>${title}</gl-sidenav-item>`;
    }

    private _renderMain(current: string | null) {
        if (!current) {
            return nothing;
        }

        switch (current) {
            case "check_mechanical_home":
                return html`<df-check-mechanical-home></df-check-mechanical-home>`;
            case "check_visual_home":
                return html`<df-check-visual-home></df-check-visual-home>`;
            case "check_primary_nozzle":
                return html`<df-check-primary-nozzle></df-check-primary-nozzle>`;
            case "check_secondary_nozzle":
                return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
            case "check_bottom_camera":
                return html`<df-check-bottom-camera></df-check-bottom-camera>`;
            case "check_feeders":
                return html`<df-check-feeders></df-check-feeders>`;
            case "check_boards":
                return html`<df-check-boards></df-check-boards>`;
            case "check_review":
                return html`<df-review-preflight></df-review-preflight>`;
            default:
                return html`<div>unknown step ${current}</div>`;
        }
    }
}
