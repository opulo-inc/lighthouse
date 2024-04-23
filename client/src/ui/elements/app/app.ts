/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, html } from "lit";
import { customElement } from "lit/decorators.js";
import { cache } from "lit/directives/cache.js";
import { getGlimmer } from "../../../core/globals";
import type { GlimmerHostConnectionState } from "../../../core/state";
import { GlimmerElement } from "../../internals/glimmer-element";
import { glimmerState } from "../../internals/glimmer-state";
import "../../internals/shoelace";
import tabGroupStyles from "../../styles/sl-tab-group.styles";
import "../debug/debug-rpc";
import "../gcode-console/gcode-console";
import "../machine-control/machine-control";
import "../system-info/system-info";
import "./connecting-to-host";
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

    @glimmerState("connection")
    protected _connectionState?: GlimmerHostConnectionState;

    override connectedCallback(): void {
        super.connectedCallback();
        void getGlimmer().initialize();
    }

    override render() {
        const connected = this._connectionState?.state == "ready";
        return html`${cache(
            connected
                ? html` <sl-tab-group class="expand-and-scroll">
                      <sl-tab slot="nav" panel="machine-control">Machine control</sl-tab>
                      <sl-tab slot="nav" panel="gcode">G-code console</sl-tab>
                      <sl-tab slot="nav" panel="sysinfo">System info</sl-tab>
                      <sl-tab slot="nav" panel="rpc">RPC status</sl-tab>
                      <sl-tab-panel name="machine-control">
                          <gl-machine-control></gl-machine-control>
                      </sl-tab-panel>
                      <sl-tab-panel name="gcode" class="expand">
                          <gl-gcode-console></gl-gcode-console>
                      </sl-tab-panel>
                      <sl-tab-panel name="sysinfo">
                          <gl-system-info></gl-system-info>
                      </sl-tab-panel>
                      <sl-tab-panel name="rpc">
                          <gl-debug-rpc></gl-debug-rpc>
                      </sl-tab-panel>
                  </sl-tab-group>`
                : html`<gl-connecting-to-host></gl-connecting-to-host>`,
        )}`;
    }
}
