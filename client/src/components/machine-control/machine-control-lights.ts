/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { TinyColor } from "@ctrl/tinycolor";
import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement, GlMenu, type GlSlider } from "@glimmer/elements";
import { element, html, live, nothing } from "@glimmer/lit";
import { motionStore, type LightRGBA } from "@glimmer/stores/motion";
import styles from "./machine-control-lights.styles";

@element
export class GlMachineControlLights extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _lights = useSelector(
        this,
        motionStore.select(({ controller }) => controller?.lights ?? {}),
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
                    <gl-slider
                        id="${name}.brightness"
                        name="${name}.brightness"
                        min="0"
                        max="255"
                        step="1"
                        tooltip="none"
                        .value=${live(a)}
                        @change=${async () => this._handleLightControlChange(name)}></gl-slider>
                    <gl-menu
                        horizontal
                        id="${name}.color"
                        name="${name}.color"
                        selected="${rgbTupleToHex([r, g, b])}"
                        @change=${async () => this._handleLightControlChange(name)}>
                        <gl-menu-item value="#ffffff" style="--color: #ffffff"></gl-menu-item>
                        <gl-menu-item value="#ff0000" style="--color: #ff0000"></gl-menu-item>
                        <gl-menu-item value="#00ff00" style="--color: #00ff00"></gl-menu-item>
                        <gl-menu-item value="#0000ff" style="--color: #0000ff"></gl-menu-item>
                    </gl-menu>
                </div>
            </gl-stack>
        `;
    }

    private _getLightBrightnessInput(which: string) {
        return this.renderRoot.querySelector<GlSlider>(`[name="${which}.brightness"]`);
    }
    private _getLightColorInput(which: string) {
        return this.renderRoot.querySelector<GlMenu>(`[name="${which}.color"]`);
    }

    private _getLightControlValues(which: string) {
        const brightnessInput = this._getLightBrightnessInput(which);
        const colorInput = this._getLightColorInput(which);

        const brightness = brightnessInput?.value ?? 255;
        const hexColor = colorInput?.selected || "#ffffff";
        const color = hexToRgbTuple(hexColor);

        return {
            brightness,
            color,
        };
    }

    private async _handleLightControlChange(which: string) {
        const { brightness, color } = this._getLightControlValues(which);
        // TODO: this should be rate-limited
        await motionStore.get().setLight(which, [...color, brightness]);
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
