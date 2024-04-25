/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "lit";
import { customElement } from "lit/decorators.js";
import type { GlimmerMachineState } from "../../../core/state";
import { GlimmerElement } from "../../internals/glimmer-element";
import { glimmerState } from "../../internals/glimmer-state";
import "../../internals/shoelace";
import "../layout";
import "./machine-control-axes";
import "./machine-control-connection";
import "./machine-control-pneumatics";
import styles from "./machine-control.styles";

@customElement("gl-machine-control")
export class GlMachineControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @glimmerState("machine")
    private _machine?: GlimmerMachineState;

    override render() {
        if (!this._machine?.connected) {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        }

        return html`<gl-stack
            ><gl-machine-control-connection></gl-machine-control-connection>
            <gl-machine-control-axes></gl-machine-control-axes>
            <gl-machine-control-pneumatics></gl-machine-control-pneumatics
        ></gl-stack>`;
    }
}
