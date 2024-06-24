/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { uppercaseFirstLetter } from "@glimmer/common/string";
import { GlimmerElement, type GlSwitch } from "@glimmer/elements";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { machineStore } from "@glimmer/stores";
import styles from "./machine-control-pneumatics.styles";

@element
export class GlMachineControlPneumatics extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @useStore()
    private _machine = machineStore;

    protected override render() {
        const { controller } = this._machine.state ?? {};
        if (!controller) {
            return nothing;
        }
        const { pumps, valves, pressures } = controller;

        const renderGroup = (which: string) => {
            const pressure = pressures[which];
            let pressureFormatted = "Unknown";

            if (pressure !== null) {
                pressureFormatted = `${pressure} Pa`;
            }

            return html`<gl-stack spacing="3">
                <h2>${uppercaseFirstLetter(which)}</h2>
                <gl-switch
                    name="${which}.pump"
                    ?checked=${pumps[which]}
                    @change=${this._handleToggle}
                    label="Pump"></gl-switch>
                <gl-switch
                    name="${which}.valve"
                    ?checked=${valves[which]}
                    @change=${this._handleToggle}
                    label="Valve"></gl-switch>
                <gl-text-field name="${which}.pressure" readonly value=${pressureFormatted} label="Pressure">
                    <gl-button
                        action
                        icon="refresh"
                        name="${which}.pressure.update"
                        @click=${() => this._handleRefresh(which)}></gl-button>
                </gl-text-field>
            </gl-stack>`;
        };
        return html`
            <gl-panel>
                <div slot="header">Pneumatics</div>
                <gl-columns>${renderGroup("left")} ${renderGroup("right")}</gl-columns>
            </gl-panel>
        `;
    }

    protected async _handleToggle(e: Event) {
        const toggle = e.target as GlSwitch;

        const [which, kind] = toggle.name.split(".") as [string, string];
        const state = toggle.checked;
        let fn;

        switch (kind) {
            case "pump":
                fn = state ? this._machine.enablePump : this._machine.disablePump;
                break;
            case "valve":
                fn = state ? this._machine.enableValve : this._machine.disableValve;
                break;
            default:
                console.warn("unexpected pneumatic control", kind, which);
                return;
        }

        await fn.call(this._machine, which);
    }

    protected async _handleRefresh(which: string) {
        await this._machine.pressure(which);
    }
}
