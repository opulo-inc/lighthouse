/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import styles from "./machine-control.styles";

import { useSelector } from "@glimmer/common/yrsa";
import { machineStore } from "@glimmer/stores/machine";
import "./machine-control-axes";
import "./machine-control-connection";
import "./machine-control-lights";
import "./machine-control-pneumatics";

@element
export class GlMachineControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _connected = useSelector(
        this,
        machineStore.select(({ ready: connected }) => connected),
    );

    override render() {
        if (!this._connected.get()) {
            return html`<gl-stack><gl-machine-control-connection></gl-machine-control-connection></gl-stack>`;
        }

        return html`<gl-stack>
            <gl-machine-control-connection></gl-machine-control-connection>
            <gl-machine-control-axes></gl-machine-control-axes>
            <gl-machine-control-pneumatics></gl-machine-control-pneumatics>
            <gl-machine-control-lights></gl-machine-control-lights>
        </gl-stack>`;
    }
}
