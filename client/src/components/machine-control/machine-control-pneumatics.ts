/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { uppercaseFirstLetter } from "@glimmer/common/string";
import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/button";
import "@glimmer/elements/icon";
import "@glimmer/elements/layout";
import "@glimmer/elements/panel";
import { formControlsStyles } from "@glimmer/elements/shoelace";
import "@glimmer/elements/switch";
import type { GlSwitch } from "@glimmer/elements/switch";
import "@glimmer/elements/text-field";
import { element, html, nothing, useStore } from "@glimmer/lit";
import { machineStore, type MachineState } from "@glimmer/stores";
import styles from "./machine-control-pneumatics.styles";

@element
export class GlMachineControlPneumatics extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

    @useStore(machineStore)
    private _machine?: MachineState;

    protected override render() {
        const { controller } = this._machine ?? {};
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
            <gl-panel fit-content>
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
                fn = state ? machineStore.enablePump : machineStore.disablePump;
                break;
            case "valve":
                fn = state ? machineStore.enableValve : machineStore.disableValve;
                break;
            default:
                console.warn("unexpected pneumatic control", kind, which);
                return;
        }

        await fn.call(machineStore, which);
    }

    protected async _handleRefresh(which: string) {
        await machineStore.pressure(which);
    }
}
