/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import { element, html, type TemplateResult } from "@glimmer/lit";

import { uppercaseFirstLetter } from "@glimmer/common/string";
import { useSelector } from "@glimmer/common/yrsa";
import { dogfoodStore, type PreflightPrompt, type PreflightUIState } from "../stores/dogfood";
import styles from "./dogfood-preflight-activity.styles";

@element
export class GlDogfoodPreflightActivity extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _state = useSelector(
        this,
        dogfoodStore.select(({ preflight }) => preflight),
    );

    override render() {
        const state = this._state.get();

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Preflight</span>
                <span slot="tabs">action: ${state.action}</span>
            </gl-workbench-header>
            <gl-sidenav slot="nav">
                ${this._renderSideNavItem("Mechanical home", state.mechanical_home_checked, true)}
                ${this._renderSideNavItem("Visual home", state.visual_home_checked, state.mechanical_home_checked)}
                ${this._renderSideNavItem("Nozzle offsets", state.nozzle_offsets_checked, state.visual_home_checked)}
                ${this._renderSideNavItem("Check feeders", state.feeders_checked, state.nozzle_offsets_checked)}
                ${this._renderSideNavItem("Check boards", state.boards_checked, state.feeders_checked)}
                ${this._renderSideNavItem("Complete", state.complete, state.boards_checked)}
            </gl-sidenav>
            <main>${this._renderStep(state)}</main>
        </gl-workbench-layout>`;
    }

    private _renderSideNavItem(name: string, state: boolean, previousStepState: boolean = true) {
        const icon = state ? "check_box" : "check_box_outline_blank";
        const selected = !state && previousStepState;
        return html`<gl-sidenav-item inert icon=${icon} ?selected=${selected}>${name}</gl-sidenav-item>`;
    }

    private _renderStep(state: PreflightUIState) {
        // TODO: Add a variable to the UI state to determine which step to show.
        if (state.action == "prompt:suspend") {
            return this._renderPromptStep(state.prompt);
        } else {
            return this._renderBusyStep(state.action);
        }
    }

    private _renderBusyStep(action: string) {
        const [name, state] = action.split(":", 2);

        let content = html`Unknown state <code>${state}</code>`;
        switch (state) {
            case "enter":
                content = html`Starting...`;
                break;
            case "suspend":
                content = html`Running...`;
                break;
            case "exit":
                content = html`Finishing...`;
                break;
        }

        return html`<gl-panel icon="progress_activity" class="step busy">
            <div slot="title">${name}</div>
            <gl-icon slot="icon" spin></gl-icon>
            <slot>
                <p>${content}</p>
            </slot>
            ${this._renderStepButtons()}
        </gl-panel>`;
    }

    private _renderPromptStep(prompt: PreflightPrompt | null) {
        const message = prompt?.message;
        const options = prompt?.options || [];
        const context = prompt?.context ?? {};

        let title = message ?? "unknown";
        let content = html`unknown prompt: ${title}`;

        // TODO: Make these real properties on both the host and client.
        const nozzle = context["nozzle"] ?? "unknown";
        const feeder = context["feeder_name"] ?? "unknown";
        const board = context["board_name"] ?? "unknown";
        const fiducial = context["fiducial_reference"] ?? "unknown";

        switch (message) {
            case "ask_mechanical_home":
                title = "Visual home";
                content = html`Machine must be mechanically homed. Confirm that the nozzles are at a safe position
                before continuing.`;
                break;
            case "ask_visual_home":
                title = "Visual home";
                content = html`The machine has already been visually homed. Would you like to redo it?`;
                break;
            case "confirm_visually_homed":
                // TODO: This should have an image and a jogger.
                title = "Confirm visual home";
                content = html`The machine has visually homed. The homing fiducial should be centered in the camera
                view.`;
                break;
            case "ask_check_nozzle_offsets":
                title = "Nozzle offsets";
                // TODO: This should show the current offsets.
                content = html`Would you like to check the nozzle offsets?`;
                break;
            case "confirm_nozzle_offset":
                title = `Confirm ${nozzle} nozzle offset`;
                // TODO: This should have an image, a jogger, and should show the measured offset.
                content = html`The ${nozzle} nozzle offset has been measured and it should be centered in the camera
                view.`;
                break;
            case "ask_check_feeders":
                title = "Check feeders";
                content = html`Would you like to check the feeders?`;
                break;
            case "ask_feeder_not_present":
                title = "Feeder not present";
                content = html`Feeder <code>${feeder}</code> is not present, check it and retry to continue.`;
                break;
            case "ask_check_feeder_location":
                title = `Check ${feeder}`;
                content = html`Would you like to check the pick location for <code>${feeder}</code>?`;
                break;
            case "confirm_feeder_location":
                title = `Check ${feeder} pick location`;
                // TODO: This should have a jogger and display the current pick location.
                content = html`Move the ${nozzle} nozzle over the the pick location for feeder <code>${feeder}</code>.`;
                break;
            case "ask_check_boards":
                title = "Check boards";
                content = html`Would you like to check the board locations?`;
                break;
            case "ask_check_board":
                title = `Check ${board}`;
                // TODO: This should show the current board pose
                content = html`Would you like to check the location of <code>${board}</code>?`;
                break;
            case "confirm_fiducial_location":
                title = `Check ${board} : ${fiducial}`;
                // TODO: This should show the the position, an image, and a jogger.
                content = html`Fiducial <code>${fiducial}</code> for <code>${board}</code> should be centered in the
                    camera view.`;
                break;
        }

        return this._renderBasicPromptStep(title, content, options);
    }

    private _renderBasicPromptStep(title: string, content: TemplateResult, options: string[]) {
        return html`<gl-panel class="step prompt">
            <div slot="title">${title}</div>
            <slot>
                <p>${content}</p>
            </slot>
            ${this._renderStepButtons(options)}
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

// TODO: This is pretty janky, but it works for now. A better solution would have the host send over a URL to the image
// instead of a big-ass data URL.
// class ActivityImage {
//     private _content: Promise<TemplateResult | typeof nothing> | null = null;

//     public render(getDataUrl: () => Promise<string | null> | null) {
//         this._content = (async () => {
//             console.log("fetching image data url", getDataUrl);
//             if (!getDataUrl) {
//                 return nothing;
//             }
//             try {
//                 const dataUrl = await getDataUrl();
//                 if (!dataUrl) {
//                     return nothing;
//                 }
//                 return html`<figure><img .src=${dataUrl} /></figure>`;
//             } catch (error) {
//                 console.error("Error fetching image data URL:", error);
//                 return nothing;
//             }
//         })();
//         return html`${until(this._content, html`<figure class="loading"></figure>`)} `;
//     }
// }
