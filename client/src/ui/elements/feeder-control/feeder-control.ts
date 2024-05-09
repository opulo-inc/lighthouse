/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, state, useStore } from "@glimmer/base/lit";
import { photonStore, type PhotonState } from "@glimmer/core/photon";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../layout";
import styles from "./feeder-control.styles";

@customElement("gl-feeder-control")
export class GlFeederControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(photonStore)
    private state?: PhotonState;

    @state()
    private _oustanding?: Promise<unknown> | undefined;

    override connectedCallback() {
        super.connectedCallback();
    }

    override render() {
        const { feeders } = this.state ?? {};

        if (!feeders) {
            return html`<div>Machine not connected</div>`;
        }

        const feederItems = [];

        for (let i = 1; i < 51; i++) {
            const present = feeders[`${i}`]?.present;
            feederItems.push(html`<sl-button ?disabled=${!present}>${i}</sl-button>`);
        }

        return html`<sl-card>
            <div slot="header">Feeders</div>
            <gl-stack>
                <div class="feeders">${feederItems}</div>
                <sl-button variant="primary" ?loading=${!!this._oustanding} @click=${this._handleScan}>Scan</sl-button>
            </gl-stack>
        </sl-card>`;
    }

    private async _handleScan() {
        const p = (this._oustanding = photonStore.scan(1, 50));
        await p;
        this._oustanding = undefined;
    }
}
