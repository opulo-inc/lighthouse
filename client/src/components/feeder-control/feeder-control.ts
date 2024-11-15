/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { photonioStore } from "@glimmer/stores/photonio";
import styles from "./feeder-control.styles";

import { useSelector } from "@glimmer/common/yrsa";
import "./feeder-control-feeder";
import "./feeder-control-feeders";
import "./feeder-control-floor-programmer";

@element
export class GlFeederControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _ready = useSelector(
        this,
        photonioStore.select(({ connected: ready }) => ready),
    );

    override render() {
        if (!this._ready.get()) {
            return html`<div>Machine not connected</div>`;
        }

        return html`<gl-stack>
            <gl-feeder-control-feeders></gl-feeder-control-feeders>
            <gl-feeder-control-feeder></gl-feeder-control-feeder>
            <gl-feeder-control-floor-programmer></gl-feeder-control-floor-programmer>
        </gl-stack>`;
    }
}
