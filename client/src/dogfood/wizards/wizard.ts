/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { humanize } from "@glimmer/common/string";
import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";

import "@glimmer/dogfood/flows/bottom-camera";
import "@glimmer/dogfood/flows/mechanical-home";
import "@glimmer/dogfood/flows/primary-nozzle";
import "@glimmer/dogfood/flows/secondary-nozzle";
import "@glimmer/dogfood/flows/setup-photon-feeder";
import "@glimmer/dogfood/flows/setup-strip-feeder";
import "@glimmer/dogfood/flows/visual-home";
import "@glimmer/dogfood/preflight/boards";
import "@glimmer/dogfood/preflight/feeders";
import "@glimmer/dogfood/preflight/review";
import "@glimmer/dogfood/setup-wizard/basic-settings";
import "@glimmer/dogfood/setup-wizard/camera-connection";
import "@glimmer/dogfood/setup-wizard/machine-connection";

import type { StepOutcome, StepState } from "./schema";
import { selectors, type Step, type Wizard } from "./store";
import styles from "./styles";

export const Steps: Record<string, { title: string; templ: ReturnType<typeof html> }> = {
    machine_connection: {
        title: "Machine connection",
        templ: html`<pf-machine-connection></pf-machine-connection>`,
    },
    camera_connection: {
        title: "Camera connection",
        templ: html`<pf-camera-connection></pf-camera-connection>`,
    },
    basic_settings: {
        title: "Basic settings",
        templ: html`<pf-basic-settings></pf-basic-settings>`,
    },
    mechanical_home: {
        title: "Mechanical home",
        templ: html`<pf-mechanical-home></pf-mechanical-home>`,
    },
    visual_home: {
        title: "Visual home",
        templ: html`<pf-visual-home></pf-visual-home>`,
    },
    primary_nozzle: {
        title: "Primary nozzle",
        templ: html`<pf-primary-nozzle></pf-primary-nozzle>`,
    },
    bottom_camera: {
        title: "Bottom camera",
        templ: html`<pf-bottom-camera></pf-bottom-camera>`,
    },
    secondary_nozzle: {
        title: "Secondary nozzle",
        templ: html`<pf-secondary-nozzle></pf-secondary-nozzle>`,
    },
    boards: {
        title: "Boards",
        templ: html`<pf-boards></pf-boards>`,
    },
    feeders: {
        title: "Feeders",
        templ: html`<pf-feeders></pf-feeders>`,
    },
    review: {
        title: "Review",
        templ: html`<pf-review></pf-review>`,
    },
    setup_photon_feeder: {
        title: "Setup photon feeder",
        templ: html`<df-setup-photon-feeder></df-setup-photon-feeder>`,
    },
    setup_strip_feeder: {
        title: "Setup strip feeder",
        templ: html`<df-setup-strip-feeder></df-setup-strip-feeder>`,
    },
};

const Icons: Record<StepState | StepOutcome, string> = {
    initial: "check_box_outline_blank",
    not_done: "check_box_outline_blank",
    completed: "check_box",
    in_progress: "check_indeterminate_small",
    skipped: "fast_forward",
    done: "check_box",
};

@element
export class DfWizard extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @watch(selectors.current)
    accessor _current!: Wizard | null;

    override render() {
        const { _current } = this;

        if (!_current) {
            return nothing;
        }

        const { name, current_step, steps } = _current;

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">${humanize(name)} Wizard</span>
            </gl-workbench-header>
            <gl-sidenav slot="nav"> ${steps.map((step) => this._renderSideNavItem(step))} </gl-sidenav>
            <main>${this._renderMain(current_step)}</main>
        </gl-workbench-layout>`;
    }

    private _renderSideNavItem({ state, outcome, name }: Step) {
        const title = Steps[name]?.title ?? humanize(name);
        const icon = Icons[state == "done" ? outcome : state];
        const inProgress = state == "in_progress";

        return html`<gl-sidenav-item inert icon=${icon} ?selected=${inProgress}>${title}</gl-sidenav-item>`;
    }

    private _renderMain(current: string | null) {
        if (!current) {
            return nothing;
        }
        return Steps[current]?.templ || html`<div>unknown step ${current}</div>`;
    }
}
