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
import "./machine-control-pneumatics";
import styles from "./machine-control.styles";

@customElement("gl-machine-control")
export class GlMachineControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @glimmerState("machine")
    private _machine?: GlimmerMachineState;

    override render() {
        const s = this._machine;

        if (!s || !s.connected || !s.controller) {
            return html`
                <div class="connection-info">
                    <sl-alert variant="danger" open><strong>Not connected</strong> </sl-alert>
                </div>
            `;
        } else {
            return html`<form
                @submit=${(e: Event) => {
                    e.preventDefault();
                }}>
                <gl-machine-controls-axes></gl-machine-controls-axes>
                <gl-machine-controls-pneumatics></gl-machine-controls-pneumatics>
            </form>`;
        }
    }
}
