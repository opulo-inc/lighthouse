/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SlChangeEvent } from "@shoelace-style/shoelace";
import { html } from "lit";
import { customElement, property } from "lit/decorators.js";
import { uppercaseFirstLetter } from "../../../base/string";
import type { GlEvent } from "../../internals/events";
import { GlimmerElement, emit } from "../../internals/glimmer-element";
import "../icon/icon";
import styles from "./machine-control-pneumatics.styles";

@customElement("gl-machine-controls-pneumatics")
export class GlMachineControlPneumatics extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @property({ attribute: false })
    public pumps: Record<string, boolean> = {};

    @property({ attribute: false })
    public valves: Record<string, boolean> = {};

    @property({ attribute: false })
    public pressures: Record<string, number> = {};

    protected override render() {
        const renderGroup = (which: string) => {
            const pressure = this.pressures[which];
            let pressureFormatted = "Unknown";

            if (pressure !== null) {
                pressureFormatted = `${pressure} Pa`;
            }

            return html` <div class="group">
                <h2>${uppercaseFirstLetter(which)}</h2>
                <sl-switch name="${which}.pump" ?checked=${this.pumps[which]}>Pump</sl-switch>
                <sl-switch name="${which}.valve" ?checked=${this.valves[which]}>Valve</sl-switch>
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
            </div>`;
        };
        return html`
            <sl-card @sl-change=${this._handleToggle}>
                <div slot="header">Pneumatics</div>
                <div class="body">${renderGroup("left")} ${renderGroup("right")}</div>
            </sl-card>
        `;
    }

    protected _handleToggle(e: SlChangeEvent) {
        const toggle = (e.target as HTMLElement).closest("sl-switch");
        if (!toggle) {
            return;
        }

        const [which, kind] = toggle.name.split(".") as [string, string];

        this[emit]("gl-machine-control-pneumatics:change", { detail: { kind, which, state: toggle.checked } });
    }

    protected _handleRefresh(which: string) {
        this[emit]("gl-machine-control-pneumatics:refresh-pressure", { detail: { which } });
    }
}

export type GlMachineControlPneumaticsChangeEvent = GlEvent<{ kind: string; which: string; state: boolean }>;
export type GlMachineControlPneumaticsRefreshPressureEvent = GlEvent<{ which: string }>;

declare global {
    interface GlobalGlEventMap {
        "gl-machine-control-pneumatics:change": GlMachineControlPneumaticsChangeEvent;
        "gl-machine-control-pneumatics:refresh-pressure": GlMachineControlPneumaticsRefreshPressureEvent;
    }
}
