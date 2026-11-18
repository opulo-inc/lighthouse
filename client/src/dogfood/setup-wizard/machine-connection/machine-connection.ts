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
import { css, element, html, live, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import type { Check } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class PfMachineConnection extends GlimmerElement {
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

    @watch(store.leaves.port)
    accessor _port!: Check["port"];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.result)
    accessor _result!: Check["result"];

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

        const port = (data["port"] ? data["port"] : null) as string | null;

        await actions.connect(port);
    }

    protected async _handleFormSubmit(e: Event) {
        e.preventDefault();
        await this._handleConnect();
    }

    protected override render(): unknown {
        const { _state, _result, _buttons, _isBusy, _port } = this;
        let buttons: any[] = [];
        let status = html`<p>unknown</p>`;

        switch (_state) {
            case "initial":
                status = html`<p>initializing...</p>`;
                break;
            case "not_connected":
                status = _result?.error
                    ? html`<gl-host-error label="Not connected" .error=${_result?.error}>Not connected</gl-host-error>`
                    : html`<gl-message>Not connected</gl-message>`;
                break;
            case "connecting":
                status = html`<gl-message loading>Connecting...</gl-message>`;
                break;
            case "connected":
                status = html`<gl-message variant="success"> Connected to ${_result?.value ?? "unknown"} </gl-message>`;
                buttons = [_buttons.confirm()];
                break;
            case "done":
                status = html`<p>Done!</p>`;
                break;
        }

        return html`<df-step-layout label="Machine connection">
            <form @submit=${this._handleFormSubmit} ?inert=${_isBusy}>
                <gl-stack padding="5 2" spacing="l">
                    <gl-field
                        label="Serial port"
                        caption="Full path to the serial port device. Use find to try to find it automatically.">
                        <gl-text-input name="port" value="${live(_port) ?? ""}"></gl-text-input>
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
