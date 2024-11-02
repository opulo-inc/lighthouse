/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { uppercaseFirstLetter } from "@glimmer/common/string";
import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement, type GlSwitch } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";
import { motionStore } from "@glimmer/stores/motion";
import styles from "./machine-control-pneumatics.styles";

@element
export class GlMachineControlPneumatics extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _pneumatics = useSelector(
        this,
        motionStore.select(({ controller }) => ({
            pumps: controller?.pumps,
            valves: controller?.valves,
            pressures: controller?.pressures,
        })),
    );

    protected override render() {
        const { pumps, valves, pressures } = this._pneumatics.get();
        if (!pumps || !valves || !pressures) {
            return nothing;
        }

        const renderGroup = (which: string) => {
            const pressure = pressures[which];
            let pressureFormatted = "Unknown";

            if (pressure !== null) {
                pressureFormatted = `${pressure} Pa`;
            }

            return html`<gl-stack spacing="3">
                <h2>${uppercaseFirstLetter(which)}</h2>
                <gl-field label="Pump">
                    <gl-switch name="${which}.pump" ?checked=${pumps[which]} @change=${this._handleToggle}></gl-switch>
                </gl-field>
                <gl-field label="Valve">
                    <gl-switch
                        name="${which}.valve"
                        ?checked=${valves[which]}
                        @change=${this._handleToggle}></gl-switch>
                </gl-field>
                <gl-field label="Pressure">
                    <gl-text-input name="${which}.pressure" readonly value=${pressureFormatted}>
                        <gl-button
                            action
                            icon="refresh"
                            name="${which}.pressure.update"
                            @click=${() => this._handleRefresh(which)}></gl-button>
                    </gl-text-input>
                </gl-field>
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

        const { enablePump, enableValve, disablePump, disableValve } = motionStore.get();

        const [which, kind] = toggle.name.split(".") as [string, string];
        const state = toggle.checked;
        let fn;

        switch (kind) {
            case "pump":
                fn = state ? enablePump : disablePump;
                break;
            case "valve":
                fn = state ? enableValve : disableValve;
                break;
            default:
                console.warn("unexpected pneumatic control", kind, which);
                return;
        }

        await fn(which);
    }

    protected async _handleRefresh(which: string) {
        await motionStore.get().readPressure(which);
    }
}
