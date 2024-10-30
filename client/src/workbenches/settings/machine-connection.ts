/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, live, nothing, query, state } from "@glimmer/lit";
import { machineioStore } from "@glimmer/stores/machineio";
import { motionStore } from "@glimmer/stores/motion";
import styles from "./machine-connection.styles";

const firmwareInfoExpr =
    /FIRMWARE_NAME:(?<firmwareName>.+?) SOURCE_CODE_URL:(?<sourceCodeUrl>.+?) PROTOCOL_VERSION:(?<protocolVersion>.+?) MACHINE_TYPE:(?<machineType>.+?) EXTRUDER_COUNT:(?<extruderCount>.+?) AXIS_COUNT:(?<axisCount>.+?) UUID:(?<uuid>.+?)(?:$|\n)/;

@element
export class GlSettingsWorkbenchMachineConnection extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @state()
    private _connecting: boolean = false;

    @query("#connect")
    private _connectForm!: HTMLFormElement;

    _firmwareInfo = useSelector(
        this,
        motionStore.select(({ controller }) => controller?.firmware_info ?? ""),
    );

    _machineio = useStore(this, machineioStore);

    override render() {
        const { connected, port, error } = this._machineio.get();
        const firmwareInfo = this._parseFirmwareInfo(this._firmwareInfo.get());

        const errorTmpl = error ? html`<gl-message variant="danger">${error}</gl-message>` : nothing;

        const connectedTmpl = connected
            ? html`<gl-message variant="success">
                  Connected to <code>${port}</code><br />
                  Machine: <code>${firmwareInfo["machineType"]}</code><br />
                  Firmware: <code>${firmwareInfo["firmwareName"]}</code><br />
              </gl-message>`
            : nothing;

        return html`<form id="connect" @submit=${this._handleConnect}>
            <gl-stack>
                <gl-button-group>
                    <gl-text-field name="port" label="Serial port" .value=${live(port ?? "")}></gl-text-field>
                    <gl-button name="connect" variant="primary" type="submit" ?loading=${this._connecting}>
                        Connect
                    </gl-button>
                </gl-button-group>
                ${errorTmpl} ${connectedTmpl}
            </gl-stack>
        </form>`;
    }

    private _parseFirmwareInfo(firmwareInfo: string) {
        return (
            firmwareInfoExpr.exec(firmwareInfo)?.groups || {
                firmwareName: firmwareInfo.slice(0, 100),
                machineType: "Unknown",
            }
        );
    }

    private async _handleConnect(e: Event) {
        e.preventDefault();
        const { connect } = machineioStore.get();

        const data = new FormData(this._connectForm);
        const port = data.get("port") as string;

        this._connecting = true;
        try {
            await connect(port);
        } finally {
            this._connecting = false;
        }
    }
}
