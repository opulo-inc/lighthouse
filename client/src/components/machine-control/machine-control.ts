/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/layout";
import "@glimmer/elements/shoelace";
import { element, html, useStore } from "@glimmer/lit";
import { machineStore, type MachineState } from "@glimmer/stores";
import "./machine-control-axes";
import "./machine-control-connection";
import "./machine-control-lights";
import "./machine-control-pneumatics";
import styles from "./machine-control.styles";

@element
export class GlMachineControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore(machineStore)
    private _machine?: MachineState;

    override render() {
        if (!this._machine?.connected) {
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
