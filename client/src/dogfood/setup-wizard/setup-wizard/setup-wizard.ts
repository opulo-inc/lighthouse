/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";

import {
    bottomCameraStore,
    primaryNozzleStore,
    secondaryNozzleStore,
    store,
    visualHomeStore,
    type Step,
} from "./store";
import styles from "./styles";

import "../../checks/bottom-camera";
import "../../checks/primary-nozzle";
import "../../checks/secondary-nozzle";
import "../../checks/visual-home";
import "../../flows/mechanical-home";
import "../../preflight/boards";
import "../../preflight/feeders";
import "../../preflight/review";

@element
export class DfSetupWizard extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @watch(store.leaves.current_step)
    accessor _currentStep!: string | null;

    @watch(store.leaves.steps)
    accessor _steps!: Step[];

    override render() {
        const { _currentStep, _steps } = this;

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Setup Wizard</span>
            </gl-workbench-header>
            <gl-sidenav slot="nav"> ${_steps.map((step) => this._renderSideNavItem(step))} </gl-sidenav>
            <main>${this._renderMain(_currentStep)}</main>
        </gl-workbench-layout>`;
    }

    private _renderSideNavItem({ state, name }: Step) {
        const title =
            {
                machine_connection: "Machine connection",
                camera_connection: "Camera connection",
                basic_settings: "Basic settings",
                mechanical_home: "Mechanical home",
                visual_home: "Visual home",
                primary_nozzle: "Primary nozzle",
                bottom_camera: "Bottom camera",
                secondary_nozzle: "Secondary nozzle",
                review: "Review",
            }[name] ?? name;

        const icon = {
            initial: "check_box_outline_blank",
            not_done: "check_box_outline_blank",
            completed: "check_box",
            in_progress: "check_indeterminate_small",
            skipped: "fast_forward",
            done: "check_box",
        }[state];

        const inProgress = state == "in_progress";

        return html`<gl-sidenav-item inert icon=${icon} ?selected=${inProgress}>${title}</gl-sidenav-item>`;
    }

    private _renderMain(current: string | null) {
        if (!current) {
            return nothing;
        }

        switch (current) {
            case "machine_connection":
                return html`<pf-machine-connection></pf-machine-connection>`;
            case "camera_connection":
                return html`<pf-camera-connection></pf-camera-connection>`;
            case "basic_settings":
                return html`<pf-basic-settings></pf-basic-settings>`;
            case "mechanical_home":
                return html`<pf-mechanical-home></pf-mechanical-home>`;
            case "visual_home":
                return html`<pf-visual-home .store=${visualHomeStore}></pf-visual-home>`;
            case "primary_nozzle":
                return html`<pf-primary-nozzle .store=${primaryNozzleStore}></pf-primary-nozzle>`;
            case "secondary_nozzle":
                return html`<pf-secondary-nozzle .store=${secondaryNozzleStore}></pf-secondary-nozzle>`;
            case "bottom_camera":
                return html`<pf-bottom-camera .store=${bottomCameraStore}></pf-bottom-camera>`;
            case "review":
                return html`<pf-review></pf-review>`;
            default:
                return html`<div>unknown step ${current}</div>`;
        }
    }
}
