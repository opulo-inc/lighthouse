/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, query, state, useStore } from "@glimmer/base/lit";
import { photonStore, type PhotonState } from "@glimmer/core/photon";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/layout";
import "../../elements/shoelace";
import { formControlsStyles } from "../../elements/shoelace";
import "./feeder-control-feeder";
import "./feeder-control-feeders";
import type { GlFeederControlFeeders } from "./feeder-control-feeders";
import "./feeder-control-floor-programmer";
import styles from "./feeder-control.styles";

@customElement("gl-feeder-control")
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
