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
import { GlimmerElement } from "../../internals/glimmer-element";
import "../../internals/shoelace";
import "./machine-control-axes";
import type { GlMachineControlAxesHomeEvent } from "./machine-control-axes";
import "./machine-control-pneumatics";
import type {
    GlMachineControlPneumaticsChangeEvent,
    GlMachineControlPneumaticsRefreshPressureEvent,
} from "./machine-control-pneumatics";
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

    private async _handleAxesHome({ detail: { axes } }: GlMachineControlAxesHomeEvent) {
        await glimmer.rpc.machine.home(axes);
    }

    private async _handlePneumaticsChange({ detail: { kind, which, state } }: GlMachineControlPneumaticsChangeEvent) {
        const machine = glimmer.rpc.machine;
        let fn;

        switch (kind) {
            case "pump":
                fn = state ? machine.enablePump : machine.disablePump;
                break;
            case "valve":
                fn = state ? machine.enableValve : machine.disableValve;
                break;
            default:
                console.warn("unexpected pneumatic control", kind, which);
                return;
        }

        await fn.call(glimmer.rpc.machine, which);
    }

    private async _handlePneumaticsRefreshPressure({
        detail: { which },
    }: GlMachineControlPneumaticsRefreshPressureEvent) {
        await glimmer.rpc.machine.pressure(which);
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
                    @gl-machine-control-axes:home=${this._handleAxesHome}></gl-machine-controls-axes>
                <gl-machine-controls-pneumatics
                    .pumps=${s.controller.pumps}
                    .valves=${s.controller.valves}
                    .pressures=${s.controller.pressures}
                    @gl-machine-control-pneumatics:change=${this._handlePneumaticsChange}
                    @gl-machine-control-pneumatics:refresh-pressure=${this
                        ._handlePneumaticsRefreshPressure}></gl-machine-controls-pneumatics>
            </form>`;
        }
    }
}
