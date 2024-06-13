/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/button";
import { GlButton } from "@glimmer/elements/button";
import "@glimmer/elements/layout";
import "@glimmer/elements/panel";
import { dotProperty, element, html, state, useStore } from "@glimmer/lit";
import { photonStore, type PhotonState } from "@glimmer/stores/photon";
import styles from "./feeder-control-feeders.styles";

@element
export class GlFeederControlFeeders extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(photonStore)
    private state?: PhotonState;

    @dotProperty()
    selectedFeederAddress?: string;

    @state()
    private _oustanding?: Promise<unknown> | undefined;

    override render() {
        const { feeders } = this.state ?? {};

        if (!feeders) {
            return html`<gl-panel fit-content>
                <div slot="header">Feeders</div>
                Machine not connected or Photon not available.
            </gl-panel>`;
        }

        const feederItems = [];

        for (let i = 1; i < 51; i++) {
            const present = feeders[`${i}`]?.present ?? false;
            const initialized = present && (feeders[`${i}`]?.initialized ?? false);
            const variant = present ? (initialized ? "success" : "primary") : "secondary";
            feederItems.push(html`<gl-button name="${i}" quiet full-width variant=${variant}>${i}</gl-button>`);
        }

        return html`<gl-panel fit-content>
            <div slot="header">Feeders</div>
            <gl-stack>
                <div class="feeders" @click=${this._handleFeederSelect}>${feederItems}</div>
                <gl-button full-width ?loading=${!!this._oustanding} @click=${this._handleScan}>Scan</gl-button>
            </gl-stack>
        </gl-panel>`;
    }

    private async _handleScan() {
        const p = (this._oustanding = photonStore.scan(1, 50));
        await p;
        this._oustanding = undefined;
    }

    private _handleFeederSelect(e: MouseEvent) {
        const btn = (e.target as HTMLElement)?.closest<GlButton>("gl-button");
        const addr = btn?.name;

        if (!addr) {
            return;
        }

        this.selectedFeederAddress = addr;

        this.dispatchEvent(new Event("change", { bubbles: true }));
    }
}
