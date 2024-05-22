/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, nothing, property, query } from "@glimmer/base/lit";
import { photonStore, type FeederState } from "@glimmer/core/photon";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/button";
import "../../elements/layout";
import "../../elements/shoelace";
import "../../elements/text-field";
import { GlTextField } from "../../elements/text-field";
import styles from "./feeder-control-feeder.styles";
import "./feeder-control-feeders";

@customElement("gl-feeder-control-feeder")
export class GlFeederControlFeeder extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @property({ attribute: false })
    public feeder?: FeederState | undefined;

    @query("[name=distance]")
    private _distanceInput!: GlTextField;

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
                <gl-stack spacing="2">
                    <gl-text-field label="Address" value="${feeder.address ?? ""}" readonly></gl-text-field>
                    <gl-text-field label="UUID" value="${feeder.uuid ?? ""}" readonly>
                        <gl-button action icon="refresh" @click=${this._handleRefreshUuid}></gl-button>
                    </gl-text-field>
                    <gl-text-field label="Protocol version" value="${feeder.protocol_version ?? ""}" readonly>
                        <gl-button action icon="refresh" @click=${this._handleRefreshProtocolVersion}></gl-button>
                    </gl-text-field>
                </gl-stack>
                <gl-stack spacing="2">
                    <gl-text-field label="Status" value="${feederStatus}" readonly>
                        ${canInitialize
                            ? html`<gl-button title="Initialize" action icon="enable" @click=${this._handleInitialize}>
                              </gl-button>`
                            : nothing}
                        <gl-button action icon="refresh" @click=${this._handleRefreshStatus}></gl-button>
                    </gl-text-field>
                    <gl-button-group>
                        <gl-text-field
                            class="grow"
                            name="distance"
                            label="Feed"
                            value="5"
                            type="number"
                            size="medium"
                            min="0"
                            max="500"
                            step="1"
                            ?disabled=${!canFeed}></gl-text-field>
                        <gl-button
                            name="backward"
                            icon="fast_rewind"
                            ?disabled=${!canFeed}
                            @click=${this._handleFeedBackward}></gl-button>
                        <gl-button
                            name="forward"
                            icon="fast_forward"
                            ?disabled=${!canFeed}
                            @click=${this._handleFeedForward}></gl-button>
                    </gl-button-group>
                    <gl-text-field
                        label="Total distance fed"
                        value="${feeder.distance_fed ?? ""}"
                        readonly></gl-text-field>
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
