/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, query } from "@glimmer/lit";
import { settingsStore, type SettingsSection } from "@glimmer/stores/settings";
import styles from "./machine.styles";

import { getFormData } from "@glimmer/lit/forms";
import "./machine-connection";

@element
export class GlSettingsWorkbenchMachine extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _motionSettings = useSelector(
        this,
        settingsStore.select(({ sections: { motion } }) => motion),
    );

    override render() {
        const motion = this._motionSettings.get();

        return html`
            <form @submit=${this._handleSubmit}>
                <gl-stack padding="3">
                    <h3>Connection</h3>
                    <gl-settings-workbench-machine-connection></gl-settings-workbench-machine-connection>

                    <h3>Motion</h3>
                    <gl-field label="Motion">
                        <label>Velocity</label>
                        <gl-text-input
                            name="motion.velocity"
                            type="number"
                            value=${motion.velocity}
                            suffix="mm/s"></gl-text-input>
                        <label>Acceleration</label>
                        <gl-text-input
                            name="motion.acceleration"
                            type="number"
                            value=${motion.acceleration}
                            suffix="mm/s²"></gl-text-input>
                    </gl-field>
                    ${_renderXYZfields({ name: "motion.limits", label: "Axis limits", values: motion.limits })}
                    ${_renderXYZfields({
                        name: "motion.park_position",
                        label: "Park position",
                        values: motion.park_position,
                    })}

                    <h3>Homing</h3>
                    ${_renderXYZfields({
                        name: "motion.homing_fiducial_position",
                        label: "Homing fiducial position",
                        values: motion.homing_fiducial_position,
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

        const data = getFormData(this._form)["motion"] as SettingsSection;
        console.log(data);

        if (!data) {
            return;
        }

        void settingsStore.get().setSection("motion", data);
    }
}

function _renderXYZfields({
    name,
    label,
    values,
}: {
    name: string;
    label: string;
    values: { x: number; y: number; z: number };
}) {
    return html` <gl-field label=${label}>
        <label>X</label>
        <gl-text-input
            horizontal
            name="${name}.x"
            type="number"
            step="0.0001"
            suffix="mm"
            value=${values.x}></gl-text-input>
        <label>Y</label>
        <gl-text-input
            horizontal
            name="${name}.y"
            type="number"
            step="0.0001"
            suffix="mm"
            value=${values.y}></gl-text-input>
        <label>Z</label>
        <gl-text-input
            horizontal
            name="${name}.z"
            type="number"
            step="0.0001"
            suffix="mm"
            value=${values.z}></gl-text-input>
    </gl-field>`;
}
