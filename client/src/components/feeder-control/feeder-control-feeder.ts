/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement, GlTextInput } from "@glimmer/elements";
import { element, html, nothing, query } from "@glimmer/lit";
import { photonioStore, type FeederState, type PhotonIOActions } from "@glimmer/stores/photonio";
import styles from "./feeder-control-feeder.styles";

import { useSelector } from "@glimmer/common/yrsa";
import "./feeder-control-feeders";

@element
export class GlFeederControlFeeder extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _feeder = useSelector(
        this,
        photonioStore.select(({ getSelected }) => getSelected()),
    );

    @query("[name=distance]")
    private _distanceInput!: GlTextInput;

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
                    <gl-field label="Address">
                        <gl-text-input value="${feeder.address ?? ""}" readonly></gl-text-input>
                    </gl-field>
                    <gl-field label="UUID">
                        <gl-text-input value="${feeder.uuid ?? ""}" readonly>
                            <gl-button action icon="refresh" @click=${this._handleRefreshUuid}></gl-button>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Protocol version">
                        <gl-text-input value="${feeder.protocol_version ?? ""}" readonly>
                            <gl-button action icon="refresh" @click=${this._handleRefreshProtocolVersion}></gl-button>
                        </gl-text-input>
                    </gl-field>
                </gl-stack>
                <gl-stack spacing="2">
                    <gl-field label="Status">
                        <gl-text-input label="" value="${feederStatus}" readonly>
                            ${canInitialize
                                ? html`<gl-button
                                      title="Initialize"
                                      action
                                      icon="enable"
                                      @click=${this._handleInitialize}>
                                  </gl-button>`
                                : nothing}
                            <gl-button action icon="refresh" @click=${this._handleRefreshStatus}></gl-button>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Feed">
                        <gl-text-input
                            class="grow"
                            name="distance"
                            label=""
                            value="5"
                            type="number"
                            size="medium"
                            min="0"
                            max="500"
                            step="1"
                            ?disabled=${!canFeed}></gl-text-input>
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
                    </gl-field>
                    <gl-field label="Total distance fed">
                        <gl-text-input value="${feeder.distance_fed ?? ""}" readonly></gl-text-input>
                    </gl-field>
                </gl-stack>
            </gl-columns>
        </gl-panel>`;
    }

    private async _action(fn: (feeder: FeederState, actions: PhotonIOActions) => Promise<void>) {
        const feeder = this._feeder.get();
        if (!feeder) {
            return;
        }
        return await fn(feeder, photonioStore.get());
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
        return await this._action(async ({ address, uuid }, { initializeFeeder: initialize }) => {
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
