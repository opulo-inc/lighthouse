/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html, nothing, useStore } from "@glimmer/base/lit";
import { uppercaseFirstLetter } from "@glimmer/base/string";
import { machineStore, type MachineState } from "@glimmer/core";
import { GlimmerElement } from "@glimmer/ui/internals";
import type { SlChangeEvent } from "@shoelace-style/shoelace";
import "../../elements/button";
import "../../elements/icon";
import "../../elements/layout";
import { formControlsStyles } from "../../elements/shoelace";
import "../../elements/text-input";
import styles from "./machine-control-pneumatics.styles";

@customElement("gl-machine-control-pneumatics")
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

            return html`<gl-stack spacing="2">
                <h2>${uppercaseFirstLetter(which)}</h2>
                <sl-switch name="${which}.pump" ?checked=${pumps[which]}>Pump</sl-switch>
                <sl-switch name="${which}.valve" ?checked=${valves[which]}>Valve</sl-switch>
                <gl-text-input name="${which}.pressure" readonly value=${pressureFormatted} label="Pressure">
                    <gl-button
                        action
                        icon="refresh"
                        name="${which}.pressure.update"
                        @click=${() => this._handleRefresh(which)}></gl-button>
                </gl-text-input>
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
