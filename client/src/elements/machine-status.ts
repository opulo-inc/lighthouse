/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, query } from "lit/decorators.js";
import { glimmer } from "../core/globals";
import { GlimmerStateController } from "./controllers/glimmer-state";
import "./debug-show-object";
import "./shoelace";
import baseStyles from "./styles";

@customElement("gl-machine-status")
export class GlMachineStatus extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                display: flex;
                flex-direction: column;
                gap: var(--sl-spacing-small);
                font-family: var(--sl-font-sans);
                font-size: var(--sl-font-size-small);
                font-weight: var(--sl-font-weight-normal);
                line-height: var(--sl-line-height-normal);
                padding: var(--sl-spacing-x-small) var(--sl-spacing-small);
            }

            .serial-port {
                display: grid;
                gap: var(--sl-spacing-small);
                grid-template-columns: 1fr min-content;
            }

            sl-button {
                align-self: end;
            }
        `,
    ];

    private _glimmerState = new GlimmerStateController(this);

    @query("#serial-port")
    private _serialPortForm!: HTMLFormElement;

    override connectedCallback(): void {
        super.connectedCallback();
    }

    private async _onSubmit(e: SubmitEvent) {
        e.preventDefault();
        const formdata = new FormData(this._serialPortForm);
        const data: Record<string, FormDataEntryValue> = Object.fromEntries(
            formdata.entries(),
        );
        const port = data["port"];

        await glimmer.connectToPort(port as string);
    }

    override render() {
        const s = this._glimmerState.value.machineStatus;

        if (!s.connected) {
            return html`
                <form
                    id="serial-port"
                    class="serial-port"
                    @submit=${this._onSubmit}>
                    <sl-input
                        name="port"
                        label="Serial port path"
                        placeholder="/dev/ttyACM0"></sl-input>
                    <sl-button name="connect" variant="primary" type="submit"
                        >Connect</sl-button
                    >
                </form>
                <div class="connection-info">
                    <sl-alert variant="danger" open>
                        ${"error" in s
                            ? html`<strong>Connection error</strong><br />
                                  ${s.error.message}<br />
                                  Update the serial port path and click
                                  "connect" to try again.`
                            : html`<strong>Not connected</strong><br />
                                  Enter a serial port path and click "connect".`}
                    </sl-alert>
                </div>
            `;
        } else {
            return html`
                <div class="connection-info">
                    <sl-alert variant="success" open>
                        <strong>Connected to ${s.port}</strong><br />
                    </sl-alert>
                </div>
                <gl-debug-show-object .object=${s}></gl-debug-show-object>
            `;
        }
    }
}
