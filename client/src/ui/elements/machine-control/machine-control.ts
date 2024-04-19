/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { serialize } from "@shoelace-style/shoelace/dist/utilities/form.js";
import { html } from "lit";
import { customElement, query } from "lit/decorators.js";
import { glimmer } from "../../../core/globals";
import { GlimmerStateController } from "../../controllers/glimmer-state";
import type { GlHomeAxesEvent } from "../../internals/events";
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import "./machine-control-axes";
import styles from "./machine-control.styles";

@customElement("gl-machine-control")
export class GlMachineControl extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _glimmerState = new GlimmerStateController(this);

    @query("form")
    private _form!: HTMLFormElement;

    override connectedCallback(): void {
        super.connectedCallback();
    }

    private async _handleAxisChange() {
        if (!this._form.checkValidity()) {
            return;
        }

        const axis_data = serialize(this._form);

        await glimmer.rpc.machine.move(axis_data);
    }

    private async _handleHomeAxes(e: GlHomeAxesEvent) {
        const axes = e.detail.axes;
        await glimmer.rpc.machine.home(axes);
    }

    override render() {
        const s = this._glimmerState.value.machineStatus;

        if (!s.connected || !s.controller) {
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
                <gl-machine-controls-axes
                    .axes=${s.controller.axes}
                    @change=${this._handleAxisChange}
                    @gl-home-axes=${this._handleHomeAxes}></gl-machine-controls-axes>
            </form>`;
        }
    }
}
