/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SlChangeEvent } from "@shoelace-style/shoelace";
import { html, nothing } from "lit";
import { customElement } from "lit/decorators.js";
import { uppercaseFirstLetter } from "../../../base/string";
import type { ControllerState } from "../../../core/rpc/machine";
import { GlimmerElement, glimmer } from "../../internals/glimmer-element";
import { glimmerState } from "../../internals/glimmer-state";
import "../icon/icon";
import "../layout";
import { formControlsStyles } from "../shoelace";
import styles from "./machine-control-pneumatics.styles";

@customElement("gl-machine-control-pneumatics")
export class GlMachineControlPneumatics extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

    @glimmerState("machine.controller")
    private _controllerState?: ControllerState;

    protected override render() {
        const c = this._controllerState;
        if (!c) {
            return nothing;
        }

        const { pumps, valves, pressures } = c;

        const renderGroup = (which: string) => {
            const pressure = pressures[which];
            let pressureFormatted = "Unknown";

            if (pressure !== null) {
                pressureFormatted = `${pressure} Pa`;
            }

            return html`<gl-stack spacing="xs">
                <h2>${uppercaseFirstLetter(which)}</h2>
                <sl-switch name="${which}.pump" ?checked=${pumps[which]}>Pump</sl-switch>
                <sl-switch name="${which}.valve" ?checked=${valves[which]}>Valve</sl-switch>
                <div class="input-group">
                    <sl-input name="${which}.pressure" readonly value=${pressureFormatted} label="Pressure">
                        <sl-button
                            name="${which}.pressure.update"
                            slot="suffix"
                            variant="text"
                            @click=${() => this._handleRefresh(which)}>
                            <gl-icon>refresh</gl-icon>
                        </sl-button>
                    </sl-input>
                </div>
            </gl-stack>`;
        };
        return html`
            <sl-card @sl-change=${this._handleToggle}>
                <div slot="header">Pneumatics</div>
                <gl-columns>${renderGroup("left")} ${renderGroup("right")}</gl-columns>
            </sl-card>
        `;
    }

    protected async _handleToggle(e: SlChangeEvent) {
        const toggle = (e.target as HTMLElement).closest("sl-switch");
        if (!toggle) {
            return;
        }

        const [which, kind] = toggle.name.split(".") as [string, string];
        const state = toggle.checked;
        const machine = this[glimmer].rpc.machine;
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

        await fn.call(this[glimmer].rpc.machine, which);
    }

    protected async _handleRefresh(which: string) {
        await this[glimmer].rpc.machine.pressure(which);
    }
}
