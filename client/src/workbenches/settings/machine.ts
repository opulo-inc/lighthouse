/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import styles from "./machine.styles";

@element
export class GlSettingsWorkbenchMachine extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`
            <form>
                <gl-stack padding="3">
                    <h3>Connection</h3>
                    <gl-text-field name="serial_port" label="Serial port" value=""></gl-text-field>

                    <h3>Motion</h3>
                    <gl-field-group>
                        <gl-text-field name="velocity" label="Velocity" value="" suffix="mm/s"></gl-text-field>
                        <gl-text-field name="acceleration" label="Acceleration" value="" suffix="mm/s²"></gl-text-field>
                    </gl-field-group>
                    ${_renderXYZfields({ name: "limits", label: "Axis limits" })}
                    ${_renderXYZfields({ name: "park", label: "Park location" })}

                    <h3>Homing</h3>
                    ${_renderXYZfields({ name: "homing_fiducial", label: "Homing fiducial location" })}

                    <h3>Nozzle</h3>
                    ${_renderXYZfields({ name: "nozzle_offset", label: "Nozzle offset" })}
                </gl-stack>
            </form>
        `;
    }
}

function _renderXYZfields({ name, label }: { name: string; label: string }) {
    return html` <gl-field-group label=${label}>
        <gl-text-field
            horizontal
            name="${name}.x"
            label="X"
            type="number"
            step="0.0001"
            suffix="mm"
            value=""></gl-text-field>
        <gl-text-field
            horizontal
            name="${name}.y"
            label="Y"
            type="number"
            step="0.0001"
            suffix="mm"
            value=""></gl-text-field>
        <gl-text-field
            horizontal
            name="${name}.z"
            label="Z"
            type="number"
            step="0.0001"
            suffix="mm"
            value=""></gl-text-field>
    </gl-field-group>`;
}
