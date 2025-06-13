/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, until, type TemplateResult } from "@glimmer/lit";

import { uppercaseFirstLetter } from "@glimmer/common/string";
import { useSelector } from "@glimmer/common/yrsa";
import { dogfoodStore, getPreflightPromptMessage, type PreflightUIState } from "../stores/dogfood";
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

        return html` <gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Preflight</span>
                <span slot="tabs">action: ${state.action}</span>
            </gl-workbench-header>
            <gl-sidenav slot="nav">
                ${this._renderStepItem("Mechanical home", state.mechanical_home_checked, true)}
                ${this._renderStepItem("Visual home", state.visual_home_checked, state.mechanical_home_checked)}
                ${this._renderStepItem("Nozzle offsets", state.nozzle_offsets_checked, state.visual_home_checked)}
                ${this._renderStepItem("Check feeders", state.feeders_checked, state.nozzle_offsets_checked)}
                ${this._renderStepItem("Check boards", state.boards_checked, state.feeders_checked)}
                ${this._renderStepItem("Complete", state.complete, state.boards_checked)}
            </gl-sidenav>
            <main>${this._renderPrompt(state)}</main>
        </gl-workbench-layout>`;
    }

    private _renderStepItem(name: string, state: boolean, previousStepState: boolean = true) {
        const icon = state ? "check_box" : "check_box_outline_blank";
        const selected = !state && previousStepState;
        return html`<gl-sidenav-item inert icon=${icon} ?selected=${selected}>${name}</gl-sidenav-item>`;
    }

    private _visualHomeImage = new ActivityImage();
    private _nozzleOffsetImage = new ActivityImage();

    private _renderPrompt(state: PreflightUIState) {
        const promptMessage = getPreflightPromptMessage(state.prompt);
        const promptOptions = state.prompt?.options || [];

        const buttons = promptOptions.map((option) => this._renderPromptButton(option));

        let image: TemplateResult | typeof nothing = nothing;

        if (state.prompt?.message == "confirm_visually_homed") {
            image = html`<div class="prompt-image">
                ${this._visualHomeImage.render(dogfoodStore.get().preflightGetVisualHomeImage)}
            </div>`;
        }
        if (state.prompt?.message == "confirm_nozzle_offset") {
            image = html`<div class="prompt-image">
                ${this._nozzleOffsetImage.render(dogfoodStore.get().preflightGetNozzleOffsetCalibrationImage)}
            </div>`;
        }

        return html`
            <gl-stack align-content="space-between" class="prompt">
                <p>${promptMessage}</p>
                ${image}
                <gl-button-group align="right" @--button-click=${this._handlePromptButtonClick}>
                    <gl-button quiet variant="ghost" @--button-click=${this._handleCancelClick}>Cancel</gl-button>
                    ${buttons}
                </gl-button-group>
            </gl-stack>
        `;
    }

    private async _handleCancelClick(e: ButtonClickEvent) {
        e.stopPropagation();
        await dogfoodStore.get().preflightCancel();
    }

    private _renderPromptButton(option: string) {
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

    private async _handlePromptButtonClick(event: ButtonClickEvent) {
        const {
            source: { name },
        } = event;

        await dogfoodStore.get().preflightAnswerPrompt(name);
    }
}

// TODO: This is pretty janky, but it works for now. A better solution would have the host send over a URL to the image
// instead of a big-ass data URL.
class ActivityImage {
    private _content: Promise<TemplateResult | typeof nothing> | null = null;

    public render(getDataUrl: () => Promise<string | null> | null) {
        this._content = (async () => {
            console.log("fetching image data url", getDataUrl);
            if (!getDataUrl) {
                return nothing;
            }
            try {
                const dataUrl = await getDataUrl();
                if (!dataUrl) {
                    return nothing;
                }
                return html`<figure><img .src=${dataUrl} /></figure>`;
            } catch (error) {
                console.error("Error fetching image data URL:", error);
                return nothing;
            }
        })();
        return html`${until(this._content, html`<figure class="loading"></figure>`)} `;
    }
}
