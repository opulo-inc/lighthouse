/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { pnpStore, type PNPState } from "@glimmer/stores/pnp";

@element
export class GlPnpDebug extends GlimmerElement {
    // static override styles = [...GlimmerElement.styles, styles];

    private _state = useSelector<PNPState>(
        this,
        pnpStore.select((s) => s),
    );

    override render() {
        const { connected, homed, xy_calibrated, xy_offset, head_position, machine_position, nozzles } =
            this._state.get();

        return html`<gl-panel style="width: var(--size-container-4);">
                <gl-stack spacing="1">
                    <gl-field label="Connected">
                        <gl-switch name="connected" ?checked=${connected} readonly></gl-switch>
                    </gl-field>
                    <gl-field label="Homed">
                        <gl-switch name="homed" ?checked=${homed} readonly></gl-switch>
                    </gl-field>
                    <gl-field label="XY Calibrated">
                        <gl-switch name="xy_calibrated" ?checked=${xy_calibrated} readonly></gl-switch>
                    </gl-field>
                    <gl-field label="XY Offset" horizontal>
                        <label>X</label>
                        <gl-text-input name="xy_offset.x" value="${xy_offset[0].toFixed(3)}" readonly></gl-text-input>
                        <label>Y</label>
                        <gl-text-input name="xy_offset.y" value="${xy_offset[1].toFixed(3)}" readonly></gl-text-input>
                    </gl-field>
                    <gl-field label="Machine position" horizontal>
                        <label>X</label>
                        <gl-text-input
                            name="machine_position.x"
                            value="${machine_position[0].toFixed(3)}"
                            readonly></gl-text-input>
                        <label>Y</label>
                        <gl-text-input
                            name="machine_position.y"
                            value="${machine_position[1].toFixed(3)}"
                            readonly></gl-text-input>
                    </gl-field>
                    <gl-field label="Head position" horizontal>
                        <label>X</label>
                        <gl-text-input
                            name="head_position.x"
                            value="${head_position[0].toFixed(3)}"
                            readonly></gl-text-input>
                        <label>Y</label>
                        <gl-text-input
                            name="head_position.y"
                            value="${head_position[1].toFixed(3)}"
                            readonly></gl-text-input>
                    </gl-field>
                    <gl-field label="Left nozzle position" horizontal>
                        <label>X</label>
                        <gl-text-input
                            name="left_nozzle_position.x"
                            value="${nozzles["left"]?.position[0]?.toFixed(3) ?? 0}"
                            readonly></gl-text-input>
                        <label>Y</label>
                        <gl-text-input
                            name="left_nozzle_position.y"
                            value="${nozzles["left"]?.position[1]?.toFixed(3) ?? 0}"
                            readonly></gl-text-input>
                        <label>Z</label>
                        <gl-text-input
                            name="left_nozzle_position.z"
                            value="${nozzles["left"]?.position[2]?.toFixed(3) ?? 0}"
                            readonly></gl-text-input>
                        <label>R</label>
                        <gl-text-input
                            name="left_nozzle_position.r"
                            value="${nozzles["left"]?.rotation?.toFixed(3) ?? 0}"
                            readonly></gl-text-input>
                    </gl-field>
                    <gl-button-group>
                        <gl-button @click=${this._home}>Home</gl-button>
                        <gl-button @click=${this._calibrate_xy}>Calibrate XY</gl-button>
                    </gl-button-group>
                </gl-stack>
            </gl-panel>
            <gl-debug-show-object .object=${this._state.get()}></gl-debug-show-object>`;
    }

    private async _home() {
        await pnpStore.get().home();
    }

    private async _calibrate_xy() {
        await pnpStore.get().calibrateXY();
    }
}
