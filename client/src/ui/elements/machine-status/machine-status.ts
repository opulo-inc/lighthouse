/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
import { html, nothing } from "lit";
import { customElement, query } from "lit/decorators.js";
import type { GlimmerMachineStatus } from "../../../core/glimmer";
import { glimmer } from "../../../core/globals";
import { glimmerState } from "../../controllers/glimmer-state";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import "../debug/debug-show-object";
import styles from "./machine-status.styles";

@customElement("gl-machine-status")
export class GlMachineStatus extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @glimmerState("machineStatus")
    private _machineStatus?: GlimmerMachineStatus;

    @query("#serial-port")
    private _serialPortForm!: HTMLFormElement;

    private async _onSubmit(e: SubmitEvent) {
        e.preventDefault();
        const data = serialize(this._serialPortForm);
        const port = data["port"];
        await glimmer.connectToPort(port as string);
    }

    override render() {
        const s = this._machineStatus;

        if (!s) {
            return nothing;
        }

        if (!s.connected) {
            return html`
                <form id="serial-port" class="serial-port" @submit=${this._onSubmit}>
                    <sl-input name="port" label="Serial port path" placeholder="/dev/ttyACM0"></sl-input>
                    <sl-button name="connect" variant="primary" type="submit">Connect</sl-button>
                </form>
                <div class="connection-info">
                    <sl-alert variant="danger" open>
                        ${s.error
                            ? html`<strong>Connection error</strong><br />
                                  ${s.error.toString()}<br />
                                  Update the serial port path and click "connect" to try again.`
                            : html`<strong>Not connected</strong><br />
                                  Enter a serial port path and click "connect".`}
                    </sl-alert>
                </div>
            `;
        } else {
            return html`
                <div class="connection-info">
                    <sl-alert variant="success" open> <strong>Connected to ${s.port}</strong><br /> </sl-alert>
                </div>
                <gl-debug-show-object .object=${s}></gl-debug-show-object>
            `;
        }
    }
}
