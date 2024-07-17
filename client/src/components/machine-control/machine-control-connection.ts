/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, query, state } from "@glimmer/lit";
import { machineStore } from "@glimmer/stores/machine";
import { serialize } from "@shoelace-style/shoelace";
import styles from "./machine-control-connection.styles";

@element
export class GlMachineControlConnection extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @state()
    private _connecting: boolean = false;

    @state()
    private _loadingFirmwareInfo: boolean = false;

    @query("#connect")
    private _connectForm!: HTMLFormElement;

    _machineState = useSelector(
        this,
        machineStore.select(({ ready, error, controller }) => ({
            ready,
            error,
            firmwareInfo: controller?.firmware_info ?? "",
        })),
    );

    override render() {
        const { ready: connected, error, firmwareInfo } = this._machineState.get();

        if (connected === undefined) {
            return nothing;
        }

        const port = "TODO: Wire this back up!!";

        const errorTmpl = error ? html`<gl-message variant="danger">${error}</gl-message>` : nothing;
        const infoTmpl = connected
            ? html`<div class="input-group" @submit=${this._handleConnect}>
                  <gl-text-field label="Firmware" readonly value="${firmwareInfo}">
                      <gl-button
                          action
                          icon="refresh"
                          @click=${this._handleFirmwareInfoRefresh}
                          ?loading=${this._loadingFirmwareInfo}></gl-button>
                  </gl-text-field>
              </div>`
            : nothing;

        return html`<gl-panel>
            <div slot="header">Connection</div>
            <form id="connect" @submit=${this._handleConnect}>
                <gl-stack>
                    <gl-button-group>
                        <gl-text-field
                            name="port"
                            label="Serial port"
                            value=${port ?? ""}
                            ?readonly=${connected}></gl-text-field>
                        <gl-button
                            name="connect"
                            variant="${connected ? "accent" : "primary"}"
                            type="submit"
                            ?inert=${connected}
                            ?loading=${this._connecting}>
                            ${connected ? "Connected" : "Connect"}
                        </gl-button>
                    </gl-button-group>
                    ${errorTmpl} ${infoTmpl}
                </gl-stack>
            </form>
        </gl-panel>`;
    }

    protected async _handleConnect(e: Event) {
        e.preventDefault();
        const { ready: connected, connect } = machineStore.get();

        if (connected) {
            return;
        }

        const data = serialize(this._connectForm);
        const port = data["port"];

        this._connecting = true;
        try {
            await connect(port as string);
        } finally {
            this._connecting = false;
        }
    }

    protected async _handleFirmwareInfoRefresh(e: Event) {
        this._loadingFirmwareInfo = true;
        try {
            await machineStore.get().getFirmwareInfo();
        } finally {
            this._loadingFirmwareInfo = false;
        }
    }
}
