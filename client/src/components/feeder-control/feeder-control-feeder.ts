/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement, GlTextField } from "@glimmer/elements";
import { element, html, nothing, query } from "@glimmer/lit";
import { photonStore, type FeederState, type PhotonActions } from "@glimmer/stores/photon";
import styles from "./feeder-control-feeder.styles";

import { useSelector } from "@glimmer/common/yrsa";
import "./feeder-control-feeders";

@element
export class GlFeederControlFeeder extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _feeder = useSelector(
        this,
        photonStore.select(({ getSelected }) => getSelected()),
    );

    @query("[name=distance]")
    private _distanceInput!: GlTextField;

    override render() {
        const feeder = this._feeder.get();

        if (!feeder) {
            return html`<gl-panel>
                <div slot="header">Feeder details</div>
                No feeder selected
            </gl-panel>`;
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

        return html`<gl-panel>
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
        </gl-panel>`;
    }

    private async _action(fn: (feeder: FeederState, actions: PhotonActions) => Promise<void>) {
        const feeder = this._feeder.get();
        if (!feeder) {
            return;
        }
        return await fn(feeder, photonStore.get());
    }

    private async _handleRefreshUuid() {
        return await this._action(async ({ address }, { getUuid }) => {
            await getUuid(address);
        });
    }

    private async _handleRefreshProtocolVersion() {
        return await this._action(async ({ address }, { getProtocolVersion }) => {
            await getProtocolVersion(address);
        });
    }

    private async _handleRefreshStatus() {
        return await this._action(async ({ address }, { getUuid, getFeedStatus }) => {
            // TODO: The host should have an easy way to refresh everything about
            // a feeder.
            const present = await getUuid(address);
            if (present) {
                await getFeedStatus(address);
            }
        });
    }

    private async _handleInitialize() {
        return await this._action(async ({ address, uuid }, { initialize }) => {
            if (!uuid) {
                return;
            }
            return await initialize(address, uuid);
        });
    }

    private async _handleFeed(direction: number) {
        return await this._action(async ({ address }, { feed }) => {
            const distance = this._distanceInput.valueAsNumber;
            await feed(address, distance * direction);
        });
    }

    private async _handleFeedForward() {
        await this._handleFeed(1);
    }

    private async _handleFeedBackward() {
        await this._handleFeed(-1);
    }
}
