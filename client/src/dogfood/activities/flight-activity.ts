/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing } from "@glimmer/lit";

import { useSelector } from "@glimmer/common/yrsa";
import { dogfoodStore } from "../stores/dogfood";
import styles from "./flight-activity.styles";

import { uppercaseFirstLetter } from "@glimmer/common/string";
import "./camera-preview";

@element
export class GlDogfoodFlightActivity extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    private _state = useSelector(
        this,
        dogfoodStore.select(({ flight }) => flight),
    );

    override render() {
        const state = this._state.get();
        if (!state) {
            return nothing;
        }
        const context = state.context ?? {};

        console.log(state);

        return html`<gl-workbench-layout>
            <gl-workbench-header slot="header">
                <span slot="title">Flight</span>
                <gl-button slot="actions" variant="danger" icon="cancel" @click=${this._handleCancelClick}>
                    Cancel
                </gl-button>
            </gl-workbench-header>
            <main>
                <gl-panel class="step" icon="flight" title=${state.prompt.message ?? "unknown"}>
                    <gl-stack horizontal>
                        <gl-dogfood-camera-preview live="bottom"></gl-dogfood-camera-preview>
                        <div class="context">
                            ${Object.entries(context).map(([key, value]) => {
                                return html`<dl>
                                    <dt>${key}</dt>
                                    <dd>${value}</dd>
                                </dl>`;
                            })}
                            ${this._renderStepButtons(state.prompt.options ?? [])}
                        </div>
                    </gl-stack>
                </gl-panel>
            </main>
        </gl-workbench-layout>`;
    }

    private _renderStepButtons(options: string[] = []) {
        const buttons = options.map((option) => this._renderStepButton(option));
        return html`<gl-button-group align="right" @--button-click=${this._handleStepButtonClick}>
            <gl-button quiet variant="ghost" @--button-click=${this._handleCancelClick}>Cancel</gl-button>
            ${buttons}
        </gl-button-group>`;
    }

    private _renderStepButton(option: string) {
        switch (option) {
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

    private async _handleStepButtonClick() {
        // await dogfoodStore.get().flightAdvance();
    }

    private async _handleCancelClick() {
        await dogfoodStore.get().flightCancel();
    }
}
