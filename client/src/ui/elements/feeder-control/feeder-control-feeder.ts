/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, nothing, property, query } from "@glimmer/base/lit";
import { photonStore, type FeederState } from "@glimmer/core/photon";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../layout";
import "../shoelace";
import { SlInput, formControlsStyles } from "../shoelace";
import styles from "./feeder-control-feeder.styles";
import "./feeder-control-feeders";

@customElement("gl-feeder-control-feeder")
export class GlFeederControlFeeder extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

    @property({ attribute: false })
    public feeder?: FeederState | undefined;

    @query("[name=distance]")
    private _distanceInput!: SlInput;

    override render() {
        const feeder = this.feeder;

        if (!feeder) {
            return html`<sl-card>
                <div slot="header">Feeder details</div>
                No feeder selected
            </sl-card>`;
        }

        let feederStatus = "Not present";
        let canInitialize = false;
        let canFeed = false;
        if (feeder.present) {
            if (feeder.feeding) {
                feederStatus = "Feeding";
            } else if (feeder.initialized) {
                feederStatus = "Ready";
                canFeed = true;
            } else {
                feederStatus = "Present, uninitialized";
                canInitialize = true;
            }
        }

        return html`<sl-card>
            <div slot="header">Feeder details</div>
            <gl-columns>
                <gl-stack spacing="xs">
                    <sl-input label="Address" value="${feeder.address ?? ""}" readonly></sl-input>
                    <sl-input label="UUID" value="${feeder.uuid ?? ""}" readonly>
                        <sl-button slot="suffix" variant="text" @click=${this._handleRefreshUuid}>
                            <gl-icon>refresh</gl-icon>
                        </sl-button>
                    </sl-input>
                    <sl-input label="Protocol version" value="${feeder.protocol_version ?? ""}" readonly>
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
                    <sl-input label="Total distance fed" value="${feeder.distance_fed ?? ""}" readonly></sl-input>
                </gl-stack>
            </gl-columns>
        </sl-card>`;
    }

    private async _handleRefreshUuid() {
        if (!this.feeder) {
            return;
        }
        await photonStore.getUuid(this.feeder.address);
    }

    private async _handleRefreshProtocolVersion() {
        if (!this.feeder) {
            return;
        }
        await photonStore.getProtocolVersion(this.feeder.address);
    }

    private async _handleRefreshStatus() {
        if (!this.feeder) {
            return;
        }
        // TODO: The host should have an easy way to refresh everything about
        // a feeder.
        const present = await photonStore.getUuid(this.feeder.address);
        if (present) {
            await photonStore.feedStatus(this.feeder.address);
        }
    }

    private async _handleInitialize() {
        if (!this.feeder || !this.feeder.uuid) {
            return;
        }
        await photonStore.initializeFeeder(this.feeder.address, this.feeder.uuid);
    }

    private async _handleFeed(direction: number) {
        if (!this.feeder) {
            return;
        }
        const distance = this._distanceInput.valueAsNumber;
        await photonStore.feed(this.feeder.address, distance * direction);
    }

    private async _handleFeedForward() {
        await this._handleFeed(1);
    }

    private async _handleFeedBackward() {
        await this._handleFeed(-1);
    }
}
