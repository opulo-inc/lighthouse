/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/layout";
import "@glimmer/elements/shoelace";
import { formControlsStyles } from "@glimmer/elements/shoelace";
import { element, html, query, state, useStore } from "@glimmer/lit";
import { photonStore, type PhotonState } from "@glimmer/stores/photon";
import "./feeder-control-feeder";
import "./feeder-control-feeders";
import type { GlFeederControlFeeders } from "./feeder-control-feeders";
import "./feeder-control-floor-programmer";
import styles from "./feeder-control.styles";

@element
export class GlFeederControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

    @useStore(photonStore)
    private state?: PhotonState;

    @state()
    private _selectedFeederAddress?: string;

    @query("gl-feeder-control-feeders")
    private _feedersEl!: GlFeederControlFeeders;

    override render() {
        const { feeders } = this.state ?? {};

        if (!feeders) {
            return html`<div>Machine not connected</div>`;
        }

        const selectedFeeder = this._selectedFeederAddress ? feeders[this._selectedFeederAddress] : undefined;

        return html`<gl-stack>
            <gl-feeder-control-feeders @change=${this._handleFeederSelect}></gl-feeder-control-feeders>
            <gl-feeder-control-feeder .feeder=${selectedFeeder}></gl-feeder-control-feeder>
            <gl-feeder-control-floor-programmer></gl-feeder-control-floor-programmer>
        </gl-stack>`;
    }

    private _handleFeederSelect() {
        const addr = this._feedersEl?.selectedFeederAddress;
        if (!addr) {
            return;
        }
        this._selectedFeederAddress = addr;
    }
}
