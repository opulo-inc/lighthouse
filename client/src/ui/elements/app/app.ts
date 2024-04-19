/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, html } from "lit";
import { customElement } from "lit/decorators.js";
import { glimmer } from "../../../core/globals";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import tabGroupStyles from "../../styles/sl-tab-group.styles";
import "../debug/rpc-debug";
import "../gcode-console/gcode-console";
import "../machine-control/machine-control";
import "../machine-status/machine-status";
import "../system-info/system-info";
import themeStyles from "./theme.styles";

@customElement("gl-app")
export class GlApp extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        themeStyles,
        tabGroupStyles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;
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
                <sl-tab slot="nav" panel="machine-control">Machine control</sl-tab>
                <sl-tab slot="nav" panel="machine-status">Machine status</sl-tab>
                <sl-tab slot="nav" panel="gcode">G-code console</sl-tab>
                <sl-tab slot="nav" panel="sysinfo">System info</sl-tab>
                <sl-tab slot="nav" panel="rpc">RPC status</sl-tab>
                <sl-tab-panel name="machine-control">
                    <gl-machine-control></gl-machine-control>
                </sl-tab-panel>
                <sl-tab-panel name="machine-status">
                    <gl-machine-status></gl-machine-status>
                </sl-tab-panel>
                <sl-tab-panel name="gcode" class="expand">
                    <gl-gcode-console></gl-gcode-console>
                </sl-tab-panel>
                <sl-tab-panel name="sysinfo">
                    <gl-system-info></gl-system-info>
                </sl-tab-panel>
                <sl-tab-panel name="rpc">
                    <gl-rpc-debug></gl-rpc-debug>
                </sl-tab-panel>
            </sl-tab-group>
        `;
    }
}
