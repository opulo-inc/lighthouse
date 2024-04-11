/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement } from "lit/decorators.js";
import { glimmer } from "../core/globals";
import "./console-output";
import "./shoelace";
import baseStyles from "./styles";

@customElement("gl-app")
export class GlimmerAppElement extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;
            }

            sl-tab-group.is-full-height {
                height: 100%;
                width: 100%;

                &::part(base),
                &::part(body) {
                    height: 100%;
                }

                & sl-tab-panel {
                    height: 100%;
                }

                & sl-tab-panel::part(body),
                & sl-tab-panel::part(base) {
                    height: 100%;
                    overflow-y: auto;
                    padding: 0;
                }
            }

            [name="gcode"] form {
                height: 100%;
                display: grid;
                grid-template-columns: 4fr 1fr;
                grid-template-rows: auto min-content;

                & gl-console-output {
                    grid-area: span 1 / span 2;
                    height: 100%;
                }
            }

            [name="rpc"] > div {
                height: 100%;
                display: grid;
                grid-template-rows: min-content auto;
            }

            .rpc-status {
                font-family: var(--sl-font-sans);
                font-size: var(--sl-font-size-small);
                font-weight: var(--sl-font-weight-normal);
                color: var(--sl-color-neutral-900);
                line-height: var(--sl-line-height-normal);
                white-space: nowrap;
                padding: var(--sl-spacing-x-small);
            }
            .rpc-status.ready {
                color: var(--sl-color-success-600);
            }
            .rpc-status.closed {
                color: var(--sl-color-danger-600);
            }
        `,
    ];

    override connectedCallback(): void {
        super.connectedCallback();
        glimmer.onStateChange((state) => {
            this.requestUpdate();
        });
    }

    override render() {
        const conn_state = glimmer.state.connection;

        let conn_message;
        switch (conn_state.status) {
            case "none":
                conn_message = `Not connected`;
                break;
            case "connecting":
                conn_message = `Connecting to ${conn_state.url}...`;
                break;
            case "ready":
                conn_message = `Connected to ${conn_state.url}`;
                break;
            case "closed":
                conn_message = `Error connecting to ${conn_state.url}: ${conn_state.error}`;
                break;
        }
        const conn_info = html`<div class="rpc-status ${conn_state.status}">
            ${conn_message}
        </div>`;

        return html`
            <sl-tab-group class="is-full-height">
                <sl-tab slot="nav" panel="rpc">RPC log</sl-tab>
                <sl-tab slot="nav" panel="gcode">G-code console</sl-tab>
                <sl-tab-panel name="rpc">
                    <div>
                        ${conn_info}
                        <gl-console-output>...</gl-console-output>
                    </div>
                </sl-tab-panel>
                <sl-tab-panel name="gcode">
                    <form id="gcode">
                        <gl-console-output>...</gl-console-output>
                        <sl-input
                            name="gcode"
                            size="large"
                            placeholder="Enter G-code"></sl-input>
                        <sl-button name="send" size="large">Send</sl-button>
                    </form>
                </sl-tab-panel>
            </sl-tab-group>
        `;
    }
}
