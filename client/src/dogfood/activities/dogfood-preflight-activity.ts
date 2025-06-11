/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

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
                <gl-button slot="actions" variant="danger" icon="cancel" @click=${this._handleCancelClick}>
                    Cancel
                </gl-button>
            </gl-workbench-header>
            <gl-sidenav slot="nav">
                ${this._renderStepItem("Mechanical home", state.mechanical_home_checked, true)}
                ${this._renderStepItem("Visual home", state.visual_home_checked, state.mechanical_home_checked)}
                ${this._renderStepItem("Nozzle offsets", state.nozzle_offsets_checked, state.nozzle_offsets_checked)}
                ${this._renderStepItem("Check feeders", state.feeders_checked, state.feeders_checked)}
                ${this._renderStepItem("Check boards", state.boards_checked, state.boards_checked)}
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

    private async _handleCancelClick() {
        await dogfoodStore.get().preflightCancel();
    }

    private _renderPrompt(state: PreflightUIState) {
        const promptMessage = getPreflightPromptMessage(state.prompt);
        const promptOptions = state.prompt?.options || [];

        const buttons = promptOptions.map((option) => this._renderPromptButton(option));

        return html`
            <gl-center>
                <gl-stack>
                    <p>${promptMessage}</p>
                    <gl-button-group align="right" @--button-click=${this._handlePromptButtonClick}>
                        <gl-button quiet variant="danger">Cancel</gl-button>
                        ${buttons}
                    </gl-button-group>
                </gl-stack>
            </gl-center>
        `;
    }

    private _renderPromptButton(option: string) {
        switch (option) {
            case "cancel":
                return html`<gl-button quiet variant="danger" name="cancel">Cancel</gl-button>`;
            case "yes":
                return html`<gl-button variant="success" name="yes">Yes</gl-button>`;
            case "confirm":
                return html`<gl-button variant="success" name="confirm">Confirm</gl-button>`;
            case "continue":
                return html`<gl-button variant="success" name="continue">Continue</gl-button>`;
            case "skip":
                return html`<gl-button variant="secondary" name="skip">Skip</gl-button>`;
            case "retry":
                return html`<gl-button name="retry">Retry</gl-button>`;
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
