/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace";
import { html, nothing } from "lit";
import { customElement, query, state } from "lit/decorators.js";
import type { GlimmerMachineState } from "../../../core/state";
import { GlimmerElement, glimmer } from "../../internals/glimmer-element";
import { glimmerState } from "../../internals/glimmer-state";
import "../icon/icon";
import "../layout";
import { formControlsStyles } from "../shoelace";
import styles from "./machine-control-connection.styles";

@customElement("gl-machine-control-connection")
export class GlMachineControlConnection extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

    @glimmerState("machine")
    protected _machine?: GlimmerMachineState;

    @state()
    private _connecting: boolean = false;

    @state()
    private _loadingFirmwareInfo: boolean = false;

    @query("#connect")
    private _connectForm!: HTMLFormElement;

    override render() {
        const m = this._machine;

        if (!m) {
            return nothing;
        }

        const port = (m.connected ? m.port : "") ?? "";
        const firmwareInfo = (m.connected ? m.controller?.firmware_info : "") ?? "";

        const error = "error" in m ? html`<sl-alert variant="danger" open>${m.error}</sl-alert>` : nothing;
        const info = m.connected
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
                    <sl-input name="port" label="Serial port" value=${port} ?readonly=${m.connected}></sl-input>
                    <sl-button
                        name="connect"
                        variant="${m.connected ? "success" : "primary"}"
                        type="submit"
                        ?disabled=${m.connected}
                        ?loading=${this._connecting}
                        >${m.connected ? "Connected" : "Connect"}</sl-button
                    >
                </form>
                ${error} ${info}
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
            await this[glimmer].connectToPort(port as string);
        } finally {
            this._connecting = false;
        }
    }

    protected async _handleFirmwareInfoRefresh(e: Event) {
        this._loadingFirmwareInfo = true;
        try {
            await this[glimmer].rpc.machine.firmwareInfo();
        } finally {
            this._loadingFirmwareInfo = false;
        }
    }
}
