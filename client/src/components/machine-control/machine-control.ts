/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { motionStore } from "@glimmer/stores/motion";
import styles from "./machine-control.styles";

import "./machine-control-axes";
import "./machine-control-lights";
import "./machine-control-pneumatics";
import "./machine-control-virtual-axes";

@element
export class GlMachineControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _connected = useSelector(
        this,
        motionStore.select(({ ready: connected }) => connected),
    );

    override render() {
        if (!this._connected.get()) {
            return html`<gl-message>Not connected</gl-message>`;
        }

        return html`<gl-stack>
            <gl-machine-control-axes></gl-machine-control-axes>
            <gl-machine-control-virtual-axes></gl-machine-control-virtual-axes>
            <gl-machine-control-pneumatics></gl-machine-control-pneumatics>
            <gl-machine-control-lights></gl-machine-control-lights>
        </gl-stack>`;
    }
}
