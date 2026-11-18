/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import "@glimmer/dogfood/components/host-error";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements";
import { css, element, html, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import type { Check } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class PfCameraConnection extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        baseStepStyles,
        css`
            gl-message,
            gl-host-error,
            gl-host-error::part(message) {
                width: 100%;
                max-width: 100%;
            }
        `,
    ];

    @watch(store.leaves.top_device)
    accessor _topDevice!: Check["top_device"];

    @watch(store.leaves.bottom_device)
    accessor _bottomDevice!: Check["bottom_device"];

    @watch(store.leaves.top_status)
    accessor _topStatus!: Check["top_status"];

    @watch(store.leaves.bottom_status)
    accessor _bottomStatus!: Check["bottom_status"];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(isBusy)
    accessor _isBusy!: boolean;

    @query("form")
    private _form!: HTMLFormElement;

    private _buttons = defineButtons(
        {
            connect: {
                label: "connection",
                action: async () => {
                    await this._handleConnect();
                },
            },
            confirm: {
                action: actions.confirm,
                variant: "success",
            },
        },
        {
            busy: () => this._isBusy || this._state == "connecting",
        },
    );

    protected async _handleConnect() {
        const { _form } = this;

        if (!_form.checkValidity()) {
            console.log("Form is invalid");
            return;
        }

        const data = getFormData(_form);

        const topDevice = (data["top_device"] ? data["top_device"] : null) as string | null;
        const bottomDevice = (data["bottom_device"] ? data["bottom_device"] : null) as string | null;

        await actions.connect(topDevice, bottomDevice);
    }

    protected async _handleFormSubmit(e: Event) {
        e.preventDefault();
        await this._handleConnect();
    }

    protected override render(): unknown {
        const { _state, _buttons, _isBusy, _topDevice, _bottomDevice, _topStatus, _bottomStatus } = this;
        let buttons: any[] = [];
        let status = html`<p>unknown</p>`;

        let topStatus = html`<gl-message>Not connected</gl-message>`;
        if (_topStatus?.value != null) {
            topStatus = html`<gl-message variant="success">Connected to ${_topStatus.value ?? "unknown"}</gl-message>`;
        } else if (_topStatus?.error) {
            topStatus = html`<gl-host-error label="Top camera error" .error=${_topStatus.error}>
                Error connecting to top camera
            </gl-host-error>`;
        }

        let bottomStatus = html`<gl-message>Not connected</gl-message>`;
        if (_bottomStatus?.value != null) {
            bottomStatus = html`<gl-message variant="success"
                >Connected to ${_bottomStatus.value ?? "unknown"}</gl-message
            >`;
        } else if (_bottomStatus?.error) {
            bottomStatus = html`<gl-host-error label="Bottom camera error" .error=${_bottomStatus.error}>
                Error connecting to bottom camera
            </gl-host-error>`;
        }

        switch (_state) {
            case "initial":
                status = html`<p>initializing...</p>`;
                break;
            case "not_connected":
                status = html`${topStatus}${bottomStatus}`;
                break;
            case "connecting":
                status = html`<gl-message loading>Connecting...</gl-message>`;
                break;
            case "connected":
                status = html`${topStatus}${bottomStatus}`;
                buttons = [_buttons.confirm()];
                break;
            case "done":
                status = html`<p>Done!</p>`;
                break;
        }

        return html`<df-step-layout label="Camera connection">
            <form @submit=${this._handleFormSubmit} ?inert=${_isBusy}>
                <gl-stack padding="5 2" spacing="l">
                    <gl-field label="Top device" caption="Full path to the top camera device">
                        <gl-text-input name="top_device" value="${_topDevice ?? ""}"></gl-text-input>
                    </gl-field>
                    <gl-field label="Bottom device" caption="Full path to the bottom camera device">
                        <gl-text-input name="bottom_device" value="${_bottomDevice ?? ""}"></gl-text-input>
                    </gl-field>
                    <gl-button-group align="right">
                        <gl-button variant="accent" icon="search" @--button-click=${actions.find}>Find</gl-button>
                        <gl-button variant="primary" icon="usb" @--button-click=${this._handleConnect}>
                            Connect
                        </gl-button>
                    </gl-button-group>
                    <gl-field label="Status"> ${status} </gl-field>
                </gl-stack>
            </form>
            ${_buttons.cancelAndBusy()} ${buttons}
        </df-step-layout>`;
    }
}
