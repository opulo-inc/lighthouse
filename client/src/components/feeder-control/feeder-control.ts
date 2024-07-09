/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { photonStore } from "@glimmer/stores/photon";
import styles from "./feeder-control.styles";

import { useSelector } from "@glimmer/common/yrsa";
import "./feeder-control-feeder";
import "./feeder-control-feeders";
import "./feeder-control-floor-programmer";

@element
export class GlFeederControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _connected = useSelector(
        this,
        photonStore.select(({ connected }) => connected),
    );

    override render() {
        if (!this._connected.get()) {
            return html`<div>Machine not connected</div>`;
        }

        return html`<gl-stack>
            <gl-feeder-control-feeders></gl-feeder-control-feeders>
            <gl-feeder-control-feeder></gl-feeder-control-feeder>
            <gl-feeder-control-floor-programmer></gl-feeder-control-floor-programmer>
        </gl-stack>`;
    }
}
