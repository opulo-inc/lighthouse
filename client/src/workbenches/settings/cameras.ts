/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import styles from "./cameras.styles";

@element
export class GlSettingsWorkbenchCameras extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`
            <form>
                <gl-stack padding="3">
                    <h3>Preview</h3>
                    <div id="preview" style="width: 100%; aspect-ratio: 4/3; background: rebeccapurple"></div>

                    <h3>Connection</h3>
                    <gl-text-field name="device" label="Device" value=""></gl-text-field>
                    ${_renderXYZfields({ name: "location", label: "Location" })}

                    <h3>Settings</h3>
                    <gl-text-field name="brightness" label="Brightness" value=""></gl-text-field>
                    <gl-text-field name="contrast" label="Contrast" value=""></gl-text-field>
                    <gl-text-field
                        name="backlight_compensation"
                        label="Backlight compensation"
                        value=""></gl-text-field>
                    <gl-text-field name="exposure" label="Exposure" value=""></gl-text-field>
                    <gl-text-field name="focus" label="Focus" value=""></gl-text-field>
                    <gl-text-field name="gain" label="Gain" value=""></gl-text-field>
                    <gl-text-field name="gamma" label="Gamma" value=""></gl-text-field>
                    <gl-text-field name="hue" label="Hue" value=""></gl-text-field>
                    <gl-text-field name="saturation" label="Saturation" value=""></gl-text-field>
                    <gl-text-field name="sharpness" label="Sharpness" value=""></gl-text-field>
                    <gl-text-field name="white_balance" label="White balance" value=""></gl-text-field>
                    <gl-text-field name="zoom" label="Zoom" value=""></gl-text-field>
                    <gl-text-field name="power_line_frequency" label="Power line frequency" value=""></gl-text-field>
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
