/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { settingsState } from "@glimmer/stores/settings";
import styles from "./machine.styles";

@element
export class GlSettingsWorkbenchMachine extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _settings = useSelector(
        this,
        settingsState.select(({ machine }) => machine),
    );

    override render() {
        const settings = this._settings.get();

        return html`
            <form>
                <gl-stack padding="3">
                    <h3>Connection</h3>
                    <gl-text-field name="serial_port" label="Serial port" value=${settings.serial_port}></gl-text-field>

                    <h3>Motion</h3>
                    <gl-field-group>
                        <gl-text-field
                            name="velocity"
                            label="Velocity"
                            type="number"
                            value=${settings.velocity}
                            suffix="mm/s"></gl-text-field>
                        <gl-text-field
                            name="acceleration"
                            label="Acceleration"
                            type="number"
                            value=${settings.acceleration}
                            suffix="mm/s²"></gl-text-field>
                    </gl-field-group>
                    ${_renderXYZfields({ name: "limits", label: "Axis limits", values: settings.limits })}
                    ${_renderXYZfields({
                        name: "park_location",
                        label: "Park location",
                        values: settings.park_location,
                    })}

                    <h3>Homing</h3>
                    ${_renderXYZfields({
                        name: "homing_fiducial_location",
                        label: "Homing fiducial location",
                        values: settings.homing_fiducial_location,
                    })}

                    <h3>Nozzle</h3>
                    ${_renderXYZfields({
                        name: "nozzle_offset",
                        label: "Nozzle offset",
                        values: settings.nozzle_offset,
                    })}
                </gl-stack>
            </form>
        `;
    }
}

function _renderXYZfields({
    name,
    label,
    values,
}: {
    name: string;
    label: string;
    values: { x: string; y: string; z: string };
}) {
    return html` <gl-field-group label=${label}>
        <gl-text-field
            horizontal
            name="${name}.x"
            label="X"
            type="number"
            step="0.0001"
            suffix="mm"
            value=${values.x}></gl-text-field>
        <gl-text-field
            horizontal
            name="${name}.y"
            label="Y"
            type="number"
            step="0.0001"
            suffix="mm"
            value=${values.y}></gl-text-field>
        <gl-text-field
            horizontal
            name="${name}.z"
            label="Z"
            type="number"
            step="0.0001"
            suffix="mm"
            value=${values.z}></gl-text-field>
    </gl-field-group>`;
}
