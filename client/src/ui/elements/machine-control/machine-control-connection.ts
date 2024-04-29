/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, nothing, query, state, useStore } from "@glimmer/base/lit";
import { machineStore, type MachineState } from "@glimmer/core";
import { GlimmerElement } from "@glimmer/ui/internals";
import { serialize } from "@shoelace-style/shoelace";
import "../icon";
import "../layout";
import { formControlsStyles } from "../shoelace";
import styles from "./machine-control-connection.styles";

@customElement("gl-machine-control-connection")
export class GlMachineControlConnection extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

    @useStore(machineStore)
    private _machine?: MachineState;

    @state()
    private _connecting: boolean = false;

    @state()
    private _loadingFirmwareInfo: boolean = false;

    @query("#connect")
    private _connectForm!: HTMLFormElement;

    override render() {
        const { connected, port, controller, error } = this._machine ?? {};

        if (connected === undefined) {
            return nothing;
        }

        const firmwareInfo = controller?.firmware_info ?? "";

        const errorTmpl = error ? html`<sl-alert variant="danger" open>${error}</sl-alert>` : nothing;
        const infoTmpl = connected
            ? html`<div class="input-group" @submit=${this._handleConnect}>
                  <sl-input label="Firmware" readonly value="${firmwareInfo}">
                      <sl-button
                          slot="suffix"
                          variant="text"
                          @click=${this._handleFirmwareInfoRefresh}
                          ?loading=${this._loadingFirmwareInfo}>
                          <gl-icon>refresh</gl-icon>
                      </sl-button>
                  </sl-input>
              </div>`
            : nothing;

        return html`<sl-card>
            <div slot="header">Connection</div>
            <gl-stack>
                <form id="connect" class="input-with-button" @submit=${this._handleConnect}>
                    <sl-input name="port" label="Serial port" value=${port ?? ""} ?readonly=${connected}></sl-input>
                    <sl-button
                        name="connect"
                        variant="${connected ? "success" : "primary"}"
                        type="submit"
                        ?disabled=${connected}
                        ?loading=${this._connecting}
                        >${connected ? "Connected" : "Connect"}</sl-button
                    >
                </form>
                ${errorTmpl} ${infoTmpl}
            </gl-stack>
        </sl-card>`;
    }

    protected async _handleConnect(e: Event) {
        e.preventDefault();

        if (this._machine?.connected) {
            return;
        }

        const data = serialize(this._connectForm);
        const port = data["port"];

        this._connecting = true;
        try {
            await machineStore.connect(port as string);
        } finally {
            this._connecting = false;
        }
    }

    protected async _handleFirmwareInfoRefresh(e: Event) {
        this._loadingFirmwareInfo = true;
        try {
            await machineStore.firmwareInfo();
        } finally {
            this._loadingFirmwareInfo = false;
        }
    }
}
