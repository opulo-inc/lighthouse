/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { classMap, customElement, html, nothing, query, state, useStore } from "@glimmer/base/lit";
import { photonStore, type FeederState, type PhotonState } from "@glimmer/core/photon";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../layout";
import "../shoelace";
import { SlInput, formControlsStyles } from "../shoelace";
import styles from "./feeder-control.styles";

@customElement("gl-feeder-control")
export class GlFeederControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

    @useStore(photonStore)
    private state?: PhotonState;

    @state()
    private _feeder?: FeederState | undefined;

    @state()
    private _oustanding?: Promise<unknown> | undefined;

    @query("[name=distance]")
    private _distanceInput!: SlInput;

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
            const present = feeders[`${i}`]?.present ?? false;
            const initialized = present && (feeders[`${i}`]?.initialized ?? false);
            feederItems.push(html`<sl-button name="${i}" class=${classMap({ present, initialized })}>${i}</sl-button>`);
        }

        const feedersCard = html`<sl-card>
            <div slot="header">Feeders</div>
            <gl-stack>
                <div class="feeders" @click=${this._handleFeederSelect}>${feederItems}</div>
                <sl-button variant="primary" ?loading=${!!this._oustanding} @click=${this._handleScan}>Scan</sl-button>
            </gl-stack>
        </sl-card>`;

        let feederStatus = "Not present";
        let canInitialize = false;
        let canFeed = false;
        if (this._feeder?.present) {
            if (this._feeder.feeding) {
                feederStatus = "Feeding";
            } else if (this._feeder.initialized) {
                feederStatus = "Ready";
                canFeed = true;
            } else {
                feederStatus = "Present, uninitialized";
                canInitialize = true;
            }
        }

        const feederDetailCard = html`<sl-card>
            <div slot="header">Feeder details</div>
            <gl-columns>
                <gl-stack spacing="xs">
                    <sl-input label="Address" value="${this._feeder?.address ?? ""}" readonly></sl-input>
                    <sl-input label="UUID" value="${this._feeder?.uuid ?? ""}" readonly>
                        <sl-button slot="suffix" variant="text" @click=${this._handleRefreshUuid}>
                            <gl-icon>refresh</gl-icon>
                        </sl-button>
                    </sl-input>
                    <sl-input label="Protocol version" value="${this._feeder?.protocol_version ?? ""}" readonly>
                        <sl-button slot="suffix" variant="text" @click=${this._handleRefreshProtocolVersion}>
                            <gl-icon>refresh</gl-icon>
                        </sl-button>
                    </sl-input>
                </gl-stack>
                <gl-stack spacing="xs">
                    <sl-input label="Status" value="${feederStatus}" readonly>
                        ${canInitialize
                            ? html`<sl-button
                                  title="Initialize"
                                  slot="suffix"
                                  variant="text"
                                  @click=${this._handleInitialize}>
                                  <gl-icon>enable</gl-icon>
                              </sl-button>`
                            : nothing}
                        <sl-button slot="suffix" variant="text" @click=${this._handleRefreshStatus}>
                            <gl-icon>refresh</gl-icon>
                        </sl-button>
                    </sl-input>
                    <div class="input-with-button">
                        <sl-input
                            class="grow"
                            name="distance"
                            label="Feed"
                            value="5"
                            type="number"
                            size="medium"
                            min="0"
                            max="500"
                            step="1"
                            ?disabled=${!canFeed}></sl-input>
                        <sl-button
                            name="backward"
                            size="medium"
                            ?disabled=${!canFeed}
                            @click=${this._handleFeedBackward}>
                            <gl-icon>fast_rewind</gl-icon>
                        </sl-button>
                        <sl-button name="forward" size="medium" ?disabled=${!canFeed} @click=${this._handleFeedForward}>
                            <gl-icon>fast_forward</gl-icon>
                        </sl-button>
                    </div>
                    <sl-input
                        label="Total distance fed"
                        value="${this._feeder?.distance_fed ?? ""}"
                        readonly></sl-input>
                </gl-stack>
            </gl-columns>
        </sl-card>`;

        return html`<gl-stack>${feedersCard} ${feederDetailCard}</gl-stack>`;
    }

    private async _handleScan() {
        const p = (this._oustanding = photonStore.scan(1, 50));
        await p;
        this._oustanding = undefined;
    }

    private _handleFeederSelect(e: MouseEvent) {
        const btn = (e.target as HTMLElement)?.closest("sl-button");
        const addr = btn?.name;

        if (!addr) {
            return;
        }

        this._feeder = this.state?.feeders?.[addr];
    }

    private _updateFeederData() {
        // Plucks new information about the currently selected feeder from
        // the main state.
        if (!this._feeder) {
            return;
        }
        this._feeder = this.state?.feeders?.[this._feeder.address];
    }

    private async _handleRefreshUuid() {
        if (!this._feeder) {
            return;
        }
        await photonStore.getUuid(this._feeder.address);
        this._updateFeederData();
    }

    private async _handleRefreshProtocolVersion() {
        if (!this._feeder) {
            return;
        }
        await photonStore.getProtocolVersion(this._feeder.address);
        this._updateFeederData();
    }

    private async _handleRefreshStatus() {
        if (!this._feeder) {
            return;
        }
        // TODO: The host should have an easy way to refresh everything about
        // a feeder.
        await photonStore.getUuid(this._feeder.address);
        if (this.state?.feeders?.[this._feeder.address]?.present) {
            await photonStore.feedStatus(this._feeder.address);
        }
        this._updateFeederData();
    }

    private async _handleInitialize() {
        if (!this._feeder || !this._feeder.uuid) {
            return;
        }
        await photonStore.initializeFeeder(this._feeder.address, this._feeder.uuid);
        this._updateFeederData();
    }

    private async _handleFeed(direction: number) {
        if (!this._feeder) {
            return;
        }
        const distance = this._distanceInput.valueAsNumber;
        await photonStore.feed(this._feeder.address, distance * direction);
        this._updateFeederData();
    }

    private async _handleFeedForward() {
        await this._handleFeed(1);
    }

    private async _handleFeedBackward() {
        await this._handleFeed(-1);
    }
}
