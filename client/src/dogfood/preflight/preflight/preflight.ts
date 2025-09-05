/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";

import { store, type Step, type StepName } from "./store";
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

    private _preflight = useSelector(
        this,
        store.select(({ current_step, steps }) => ({ current_step, steps })),
    );

    override render() {
        const { current_step, steps } = this._preflight.get();

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Preflight</span>
            </gl-workbench-header>
            <gl-sidenav slot="nav"> ${steps.map((step) => this._renderSideNavItem(step))} </gl-sidenav>
            <main>${this._renderMain(current_step)}</main>
        </gl-workbench-layout>`;
    }

    private _renderSideNavItem({ state, name }: Step) {
        const title =
            {
                mechanical_home: "Mechanical home",
                visual_home: "Visual home",
                primary_nozzle: "Primary nozzle",
                bottom_camera: "Bottom camera",
                secondary_nozzle: "Secondary nozzle",
                feeders: "Feeders",
                boards: "Boards",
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

    private _renderMain(current: StepName | null) {
        if (!current) {
            return nothing;
        }

        switch (current) {
            case "mechanical_home":
                return html`<df-check-mechanical-home></df-check-mechanical-home>`;
            case "visual_home":
                return html`<df-check-visual-home></df-check-visual-home>`;
            case "primary_nozzle":
                return html`<df-check-primary-nozzle></df-check-primary-nozzle>`;
            case "secondary_nozzle":
                return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
            case "bottom_camera":
                return html`<df-check-bottom-camera></df-check-bottom-camera>`;
            case "feeders":
                return html`<df-check-feeders></df-check-feeders>`;
            case "boards":
                return html`<df-check-boards></df-check-boards>`;
            case "review":
                return html`<df-review-preflight></df-review-preflight>`;
        }
    }
}
