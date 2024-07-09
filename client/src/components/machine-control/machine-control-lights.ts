/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { TinyColor } from "@ctrl/tinycolor";
import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement, type GlRange } from "@glimmer/elements";
import { SlColorPicker, formControlsStyles } from "@glimmer/elements/shoelace";
import { element, html, nothing } from "@glimmer/lit";
import { machineStore, type LightRGBA } from "@glimmer/stores/machine";
import styles from "./machine-control-lights.styles";

@element
export class GlMachineControlLights extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formControlsStyles, styles];

    private _lights = useSelector(
        this,
        machineStore.select(({ controller }) => controller?.lights ?? {}),
    );

    override render() {
        const _lights = this._lights.get();
        if (!_lights) {
            return nothing;
        }

        return html`<gl-panel>
            <div slot="header">Lights</div>
            <gl-stack>
                ${this.renderColorControl("top", "Top", _lights["top"])}
                ${this.renderColorControl("bottom", "Bottom", _lights["bottom"])}
            </gl-stack>
        </gl-panel>`;
    }

    private renderColorControl(name: string, label: string, rgba?: LightRGBA) {
        if (!rgba) {
            return nothing;
        }
        const [r, g, b, a] = rgba;

        return html`
            <gl-stack spacing="2" class="light-control">
                <label for="${name}.color">${label}</label>
                <div class="inputs">
                    <gl-range
                        id="${name}.brightness"
                        name="${name}.brightness"
                        min="0"
                        max="255"
                        step="1"
                        tooltip="none"
                        value=${a}
                        @change=${async () => this._handleLightControlChange(name)}></gl-range>
                    <sl-color-picker
                        name="${name}.color"
                        value=${rgbTupleToHex([r, g, b])}
                        label="Select a color"
                        swatches="#FFFFFF; #FF0000; #00FF00; #0000FF;"
                        @sl-change=${async () => this._handleLightControlChange(name)}></sl-color-picker>
                </div>
            </gl-stack>
        `;
    }

    private _getLightBrightnessInput(which: string) {
        return this.renderRoot.querySelector<GlRange>(`[name="${which}.brightness"]`);
    }
    private _getLightColorInput(which: string) {
        return this.renderRoot.querySelector<SlColorPicker>(`[name="${which}.color"]`);
    }

    private _getLightControlValues(which: string) {
        const brightnessInput = this._getLightBrightnessInput(which);
        const colorInput = this._getLightColorInput(which);

        const brightness = brightnessInput?.value ?? 255;
        const hexColor = colorInput?.getFormattedValue("hex") ?? "#FFF";
        const color = hexToRgbTuple(hexColor);

        return {
            brightness,
            color,
        };
    }

    private async _handleLightControlChange(which: string) {
        const { brightness, color } = this._getLightControlValues(which);
        // TODO: this should be rate-limited
        await machineStore.get().setLight(which, [...color, brightness]);
    }
}

function rgbTupleToHex(rgb: [number, number, number]): string {
    const parsedColor = new TinyColor({ r: rgb[0], g: rgb[1], b: rgb[2] });
    const hexColor = parsedColor.toHexString();
    return hexColor;
}

function hexToRgbTuple(hex: string): [number, number, number] {
    const parsedColor = new TinyColor(hex);
    return [parsedColor.r, parsedColor.g, parsedColor.b];
}
