/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, type TemplateResult } from "@glimmer/lit";

import { uppercaseFirstLetter } from "@glimmer/common/string";
import { useSelector } from "@glimmer/common/yrsa";
import { dogfoodStore, type PreflightUIState, type StepStatus } from "../stores/dogfood";
import styles from "./preflight-activity.styles";

import "./camera-preview";
import "./jogger";

@element
export class GlDogfoodPreflightActivity extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _state = useSelector(
        this,
        dogfoodStore.select(({ preflight }) => preflight),
    );

    override render() {
        const state = this._state.get();
        const { steps } = state;

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Preflight</span>
            </gl-workbench-header>
            <gl-sidenav slot="nav">
                ${this._renderSideNavItem("Mechanical home", steps.check_mechanical_home)}
                ${this._renderSideNavItem("Visual home", steps.check_visual_home)}
                ${this._renderSideNavItem("Check nozzles", steps.check_nozzles)}
                ${this._renderSideNavItem("Check feeders", steps.check_feeders)}
                ${this._renderSideNavItem("Check boards", steps.check_boards)}
                ${this._renderSideNavItem("Complete", steps.check_flight)}
            </gl-sidenav>
            <main>${this._renderStep(state)}</main>
        </gl-workbench-layout>`;
    }

    private _renderSideNavItem(name: string, state: StepStatus) {
        let icon = "check_box_outline_blank";
        switch (state) {
            case "complete":
                icon = "check_box";
                break;
            case "not_run":
                icon = "check_box_outline_blank";
                break;
            case "skipped":
                icon = "fast_forward";
                break;
            case "pending":
                icon = "check_indeterminate_small";
                break;
        }
        const selected = state == "pending";
        return html`<gl-sidenav-item inert icon=${icon} ?selected=${selected}>${name}</gl-sidenav-item>`;
    }

    private _renderStep(state: PreflightUIState) {
        // TODO: Add a variable to the UI state to determine which step to show.
        if (state.action?.name == "prompt:suspend") {
            return this._renderPromptStep(state);
        } else {
            return this._renderBusyStep(state);
        }
    }

    private _renderBusyStep(state: PreflightUIState) {
        const current_action = state.action?.name ?? "unknown:unknown";

        const [action_name, action_state] = current_action.split(":", 2);

        let content: TemplateResult | typeof nothing = nothing;
        switch (action_state) {
            case "enter":
                content = html`Starting...`;
                break;
            case "suspend":
                content = html`Running...`;
                break;
            case "exit":
                content = html`Finishing...`;
                break;
            default:
                console.log(state);
                content = html`Unknown state <code>${current_action}</code>`;
        }

        return html`<gl-panel icon="progress_activity" class="step busy">
            <div slot="title">${action_name}</div>
            <gl-icon slot="icon" spin></gl-icon>
            <slot>
                <p>${content}</p>
            </slot>
            ${this._renderStepButtons()}
        </gl-panel>`;
    }

    private _renderPromptStep(state: PreflightUIState) {
        const { prompt, prompt_context } = state;
        const { feeder_name, nozzle, board_name, fiducial_name } = prompt_context ?? {};

        let title = prompt.message ?? "unknown";
        let content = html`unknown prompt: ${prompt.message}`;

        // TODO: The activity should expose the current nozzle offsets.
        const machineState = dogfoodStore.get().machine;

        // TODO: The activity should expose the current feeder parts and locations.
        const feeders = dogfoodStore.get().config.feeders.feeders;
        const current_feeder_part = feeder_name ? (feeders[feeder_name]?.part_name ?? "") : "";
        const current_feeder_pick_xyz = feeder_name ? (feeders[feeder_name]?.pick_xyz ?? [0, 0, 0]) : [0, 0, 0];

        switch (prompt.message) {
            case "ask_mechanical_home":
                title = "Visual home";
                content = html`Machine must be mechanically homed. Confirm that the nozzles are at a safe position
                before continuing.`;
                break;
            case "ask_visual_home":
                title = "Visual home";
                content = html`The machine has already been visually homed. Would you like to redo it?`;
                break;
            case "retry_visual_home":
                title = `Visual home`;
                content = html`Unable to locate the homing fiducial, adjust machine position and retry.`;
                break;
            case "confirm_visually_homed":
                title = "Confirm visual home";
                content = html`The machine has visually homed. The homing fiducial should be centered in the camera
                view.`;
                break;
            case "ask_check_nozzle_offsets":
                title = "Nozzle offsets";
                content = html`<p>Would you like to check the nozzle offsets?</p>
                    <p>Current offsets are:</p>
                    <div class="nozzle-offsets">
                        <label>Left</label>
                        <span>${machineState.left_nozzle.offset[0].toFixed(2)}</span>
                        <span>${machineState.left_nozzle.offset[1].toFixed(2)}</span>
                        <span>mm</span>
                        <label>Right</label>
                        <span>${machineState.right_nozzle.offset[0].toFixed(2)}</span>
                        <span>${machineState.right_nozzle.offset[1].toFixed(2)}</span>
                        <span>mm</span>
                    </div>`;
                break;
            case "retry_calibrate_nozzle_offset":
                title = `${nozzle} nozzle offset`;
                content = html`Unable to locate nozzle, adjust machine position and retry.`;
                break;
            case "confirm_nozzle_offset":
                // TODO: This should have an image, a jogger, and should show the measured offset.
                title = `Confirm ${nozzle} nozzle offset`;
                content = html`The ${nozzle} nozzle offset has been measured and it should be centered in the camera
                view.`;
                break;
            case "ask_check_feeders":
                title = "Check feeders";
                // TODO: This should re-use the view from the feeders page of the default activity.
                content = html`
                    <p>Would you like to check the feeders?</p>
                    <div class="pick-locations">
                        ${Object.values(feeders).map(
                            (feeder) => html`
                                <label>${feeder.name}</label>
                                <span>${feeder.part_name}</span>
                                <span>${(feeder.pick_xyz ?? [0, 0, 0])[0].toFixed(2)}</span>
                                <span>${(feeder.pick_xyz ?? [0, 0, 0])[1].toFixed(2)}</span>
                                <span>${(feeder.pick_xyz ?? [0, 0, 0])[2].toFixed(2)}</span>
                                <span>mm</span>
                            `,
                        )}
                    </div>
                `;
                break;
            case "ask_feeder_not_present":
                title = "Feeder not present";
                content = html`Feeder <code>${feeder_name}</code> is not present, check it and retry to continue.`;
                break;
            case "ask_check_feeder_location":
                title = `Check ${feeder_name}`;
                content = html`<p>Would you like to check the pick location for <code>${feeder_name}</code>?</p>
                    <dl>
                        <dt>Part</dt>
                        <dd>${current_feeder_part}</dd>
                        <dt>Pick XYZ</dt>
                        <dd>${current_feeder_pick_xyz.map((v) => v.toFixed(2)).join(", ")}</dd>
                    </dl>`;
                break;
            case "confirm_feeder_location":
                // TODO: This should display the current pick location.
                title = `Check ${feeder_name} pick location`;
                content = html`Move the ${nozzle} nozzle over the the pick location for feeder
                    <code>${feeder_name}</code>.`;
                break;
            case "ask_check_boards":
                title = "Check boards";
                content = html`Would you like to check the board locations?`;
                break;
            case "ask_check_board_pose":
                // TODO: This should show the current board pose
                title = `Check ${board_name}`;
                content = html`Would you like to check the location of <code>${board_name}</code>?`;
                break;
            case "confirm_fiducial_location":
                title = `Locate ${board_name} : ${fiducial_name}`;
                content = html`Fiducial <code>${fiducial_name}</code> for <code>${board_name}</code> should be centered
                    in the camera view.`;
                break;
            case "retry_fiducial_location":
                title = `Locate ${board_name} : ${fiducial_name}`;
                content = html`Unable to locate fiducial <code>${fiducial_name}</code> for <code>${board_name}</code>,
                    adjust machine position and retry.`;
                break;
            case "ask_start_flight":
                title = "Ready for takeoff?";
                content = html`<p>All preflight checks have been completed. Start job?</p>`;
                break;
        }

        return this._renderPromptStepHelper(
            {
                title,
                content,
            },
            state,
        );
    }

    private _renderPromptStepHelper({ title, content }: PromptStep, state: PreflightUIState) {
        const { prompt, measurement, jogger } = state;

        const showLiveCamera = !measurement || !!measurement?.error || jogger?.was_jogged;
        const enableJoggerZ = jogger?.axes == "xyz";

        return html`<gl-panel class="step prompt">
            <div slot="title">${title}</div>
            <gl-stack>
                ${measurement?.error
                    ? html`<gl-message variant="danger" icon="error">
                          <code>${measurement?.error}</code>
                      </gl-message>`
                    : nothing}
                <p>${content}</p>
                ${measurement?.camera
                    ? html`<gl-dogfood-camera-preview
                          live="${measurement.camera}"
                          ?show-live=${showLiveCamera}></gl-dogfood-camera-preview>`
                    : nothing}
                ${jogger?.name
                    ? html`<gl-dogfood-jogger which=${jogger.name} ?enable-z=${enableJoggerZ}></gl-dogfood-jogger>`
                    : nothing}
            </gl-stack>
            ${this._renderStepButtons(prompt.options ?? [])}
        </gl-panel>`;
    }

    private async _handleCancelClick(e: ButtonClickEvent) {
        e.stopPropagation();
        await dogfoodStore.get().preflightCancel();
    }

    private _renderStepButtons(options: string[] = []) {
        const buttons = options.map((option) => this._renderStepButton(option));
        return html`<gl-button-group slot="footer" align="right" @--button-click=${this._handleStepButtonClick}>
            <gl-button quiet variant="ghost" @--button-click=${this._handleCancelClick}>Cancel</gl-button>
            ${buttons}
        </gl-button-group>`;
    }

    private _renderStepButton(option: string) {
        switch (option) {
            case "yes":
                return html`<gl-button variant="success" name="yes">Yes</gl-button>`;
            case "confirm":
                return html`<gl-button variant="success" name="confirm">Confirm</gl-button>`;
            case "continue":
                return html`<gl-button variant="success" name="continue">Continue</gl-button>`;
            case "skip":
                return html`<gl-button variant="secondary" name="skip">Skip</gl-button>`;
            case "retry":
                return html`<gl-button variant="accent" name="retry">Retry</gl-button>`;
            default:
                return html`<gl-button name=${option}>${uppercaseFirstLetter(option)}</gl-button>`;
        }
    }

    private async _handleStepButtonClick(event: ButtonClickEvent) {
        const {
            source: { name },
        } = event;

        await dogfoodStore.get().preflightAnswerPrompt(name);
    }
}

type PromptStep = {
    title: string;
    content: TemplateResult | string;
};
