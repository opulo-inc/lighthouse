/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { cache, css, element, html, useStore } from "@glimmer/base/lit";
import { connectionStore, type ConnectionState } from "@glimmer/core";
import designTokensStyles from "@glimmer/ui/design-tokens/design-tokens.styles";
import { GlimmerElement, glimmer } from "@glimmer/ui/internals";
import "../../elements/shoelace";
import { tabGroupStyles } from "../../elements/shoelace";
import "../connecting-to-host";
import "../debug";
import "../feeder-control";
import "../gcode-console";
import "../machine-control";
import "../project";
import "../system-info";
import appStyles from "./app.styles";

@element
export class GlApp extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        designTokensStyles,
        appStyles,
        tabGroupStyles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;
            }
        `,
    ];

    @useStore(connectionStore)
    private _connection?: ConnectionState;

    override connectedCallback(): void {
        super.connectedCallback();
        void this[glimmer].initialize();
    }

    override render() {
        const { state, error } = this._connection ?? {};

        return html`${cache(
            state == "ready"
                ? html` <sl-tab-group class="expand-and-scroll">
                      <sl-tab slot="nav" panel="project">Project</sl-tab>
                      <sl-tab slot="nav" panel="machine">Machine</sl-tab>
                      <sl-tab slot="nav" panel="feeders">Feeders</sl-tab>
                      <sl-tab slot="nav" panel="gcode">G-code console</sl-tab>
                      <sl-tab slot="nav" panel="sysinfo">System info</sl-tab>
                      <sl-tab slot="nav" panel="rpc">RPC status</sl-tab>
                      <sl-tab-panel name="project">
                          <gl-project-demo></gl-project-demo>
                      </sl-tab-panel>
                      <sl-tab-panel name="machine">
                          <gl-machine-control></gl-machine-control>
                      </sl-tab-panel>
                      <sl-tab-panel name="feeders">
                          <gl-feeder-control></gl-feeder-control>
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
                : html`<gl-connecting-to-host .state=${state} .error=${error}></gl-connecting-to-host>`,
        )}`;
    }
}
