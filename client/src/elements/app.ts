/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement } from "lit/decorators.js";
import { glimmer } from "../core/globals";
import "./console-output";
import "./machine-status";
import "./rpc-debug";
import "./shoelace";
import baseStyles from "./styles/base";
import tabGroupStyles from "./styles/tab-group";
import themeStyles from "./styles/theme";
import "./system-info";

@customElement("gl-app")
export class GlimmerAppElement extends LitElement {
    static override styles = [
        baseStyles,
        themeStyles,
        tabGroupStyles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;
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
        `,
    ];

    override connectedCallback(): void {
        super.connectedCallback();
        void glimmer.initialize();
        glimmer.onStateChange((state) => {
            console.log("state changed for app", state);
        });
    }

    override render() {
        return html`
            <sl-tab-group class="expand-and-scroll">
                <sl-tab slot="nav" panel="rpc">RPC status</sl-tab>
                <sl-tab slot="nav" panel="machine" active
                    >Machine status</sl-tab
                >
                <sl-tab slot="nav" panel="sysinfo">System info</sl-tab>
                <sl-tab slot="nav" panel="gcode">G-code console</sl-tab>
                <sl-tab-panel name="rpc">
                    <gl-rpc-debug></gl-rpc-debug>
                </sl-tab-panel>
                <sl-tab-panel name="machine">
                    <gl-machine-status></gl-machine-status>
                </sl-tab-panel>
                <sl-tab-panel name="sysinfo">
                    <gl-system-info></gl-system-info>
                </sl-tab-panel>
                <sl-tab-panel name="gcode" class="expand">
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
