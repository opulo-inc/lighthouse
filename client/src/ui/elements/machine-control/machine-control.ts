/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "lit";
import { customElement } from "lit/decorators.js";
import type { GlimmerMachineState } from "../../../core/state";
import { glimmerState } from "../../controllers/glimmer-state";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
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

        return html`<gl-machine-control-connection></gl-machine-control-connection>
            <gl-machine-control-axes></gl-machine-control-axes>
            <gl-machine-control-pneumatics></gl-machine-control-pneumatics>`;
    }
}
