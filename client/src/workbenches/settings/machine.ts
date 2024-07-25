/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, query } from "@glimmer/lit";
import { settingsStore, type SettingsState } from "@glimmer/stores/settings";
import { getFormData } from "../base";
import styles from "./machine.styles";

@element
export class GlSettingsWorkbenchMachine extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _settings = useSelector(
        this,
        settingsStore.select(({ sections: { motion, machineio } }) => ({
            motion,
            machineio,
        })),
    );

    override render() {
        const { motion, machineio } = this._settings.get();

        return html`
            <form @submit=${this._handleSubmit}>
                <gl-stack padding="3">
                    <h3>Connection</h3>
                    <gl-text-field
                        name="machineio.port"
                        label="Serial port"
                        value=${machineio.port ?? ""}></gl-text-field>
                    <gl-button type="submit">Save</gl-button>

                    <h3>Motion</h3>
                    <gl-field-group>
                        <gl-text-field
                            name="motion.velocity"
                            label="Velocity"
                            type="number"
                            value=${motion.velocity}
                            suffix="mm/s"></gl-text-field>
                        <gl-text-field
                            name="motion.acceleration"
                            label="Acceleration"
                            type="number"
                            value=${motion.acceleration}
                            suffix="mm/s²"></gl-text-field>
                    </gl-field-group>
                    ${_renderXYZfields({ name: "motion.limits", label: "Axis limits", values: motion.limits })}
                    ${_renderXYZfields({
                        name: "motion.park_location",
                        label: "Park location",
                        values: motion.park_location,
                    })}

                    <h3>Homing</h3>
                    ${_renderXYZfields({
                        name: "motion.homing_fiducial_location",
                        label: "Homing fiducial location",
                        values: motion.homing_fiducial_location,
                    })}

                    <h3>Nozzle</h3>
                    ${_renderXYZfields({
                        name: "motion.nozzle_offset",
                        label: "Nozzle offset",
                        values: motion.nozzle_offset,
                    })}
                </gl-stack>
            </form>
        `;
    }

    @query("form")
    private _form!: HTMLFormElement;

    private _handleSubmit(e: SubmitEvent) {
        e.preventDefault();
        const data = getFormData(this._form);
        console.log(data);

        void settingsStore.get().setSettings({
            // TODO: Should probably avoid doing this kind of type crime lol
            sections: data as SettingsState["sections"],
        });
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
