/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, property, state, useStore } from "@glimmer/base/lit";
import { photonStore, type PhotonState } from "@glimmer/core/photon";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/button";
import { GlButton } from "../../elements/button";
import "../../elements/layout";
import "../../elements/shoelace";
import styles from "./feeder-control-feeders.styles";

@customElement("gl-feeder-control-feeders")
export class GlFeederControlFeeders extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(photonStore)
    private state?: PhotonState;

    @property({ attribute: false })
    selectedFeederAddress?: string;

    @state()
    private _oustanding?: Promise<unknown> | undefined;

    override render() {
        const { feeders } = this.state ?? {};

        if (!feeders) {
            return html`<sl-card>
                <div slot="header">Feeders</div>
                Machine not connected or Photon not available.
            </sl-card>`;
        }

        const feederItems = [];

        for (let i = 1; i < 51; i++) {
            const present = feeders[`${i}`]?.present ?? false;
            const initialized = present && (feeders[`${i}`]?.initialized ?? false);
            const variant = present ? (initialized ? "success" : "primary") : "secondary";
            feederItems.push(html`<gl-button name="${i}" quiet full-width variant=${variant}>${i}</gl-button>`);
        }

        return html`<sl-card>
            <div slot="header">Feeders</div>
            <gl-stack>
                <div class="feeders" @click=${this._handleFeederSelect}>${feederItems}</div>
                <gl-button full-width ?loading=${!!this._oustanding} @click=${this._handleScan}>Scan</gl-button>
            </gl-stack>
        </sl-card>`;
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
