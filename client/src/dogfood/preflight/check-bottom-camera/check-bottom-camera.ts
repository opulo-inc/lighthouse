/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import "../../components/host-error";
import { Buttons } from "../components/buttons";
import "../components/camera-preview";
import { baseStepStyles } from "../components/step-layout";

import { store, type CameraCalibration, type CameraCalibrationError, type MeasureNozzleXYOptions } from "./store";

@element
export class DfCheckBottomCamera extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _state = useSelector(
        this,
        store.select(({ state, result, options }) => ({
            state,
            result,
            options,
        })),
    );

    private _buttons = new Buttons(this, store, {
        skip: {
            action: "skip",
            variant: "secondary",
        },
        start: {
            name: "continue",
            action: "start",
        },
        calibrate: {
            action: "calibrate",
        },
        confirm: {
            action: "confirm",
            variant: "success",
        },
    });

    override render() {
        const { state, result, options } = this._state.get();
        const buttons = this._buttons.render;

        const sidebarParts = [
            result?.value ? this._renderPending(result.value) : nothing,
            this._renderDetectionOptions(options),
        ];
        const cameraPart = this._renderCamera(result?.value?.image ?? null, result?.error);

        const parts = {
            initial: [
                html`<p>The bottom camera has already been calibrated, would you like to re-do it?</p>`,
                buttons({ skip: true, start: true }),
            ],
            calibrating: [
                html`<p>Calibrating...</p>`,
                buttons({ calibrate: false, confirm: false }),
                cameraPart,
                ...sidebarParts,
            ],
            calibrated: [
                html`<p>
                    The bottom camera has been measured. Double check the camera parameters and that the nozzle is
                    centered in the camera's view.
                </p>`,
                buttons({ calibrate: true, confirm: true }),
                cameraPart,
                ...sidebarParts,
            ],
            errored: [
                html`<p>An error occurred, try adjusting the detection options and retrying.</p>`,
                buttons({ calibrate: true, confirm: false }),
                cameraPart,
                ...sidebarParts,
            ],
            confirmed: nothing,
            skipped: nothing,
        }[state];

        return html`<df-step-layout title="Bottom camera"> ${parts} </df-step-layout>`;
    }

    private _renderCamera(image: string | null, error?: CameraCalibrationError | null) {
        return html`<df-camera-preview
            slot="camera"
            show-bottom
            ?show-vision=${!!image}
            selected=${image ? "vision" : "bottom"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderPending({
        position: [x, y],
        image_size: [w, h],
        pixels_per_mm,
        is_y_flipped: flip_y,
    }: CameraCalibration) {
        return html`<gl-panel slot="sidebar" title="Bottom Camera" icon="mystery">
            <gl-stack>
                <gl-field label="X">
                    <gl-text-input readonly value="${x.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Y">
                    <gl-text-input readonly value="${y.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Width">
                    <gl-text-input readonly value="${w.toFixed(3)}" suffix="px"></gl-text-input>
                </gl-field>
                <gl-field label="Height">
                    <gl-text-input readonly value="${h.toFixed(3)}" suffix="px"></gl-text-input>
                </gl-field>
                <gl-field label="Pixels per millimeter">
                    <gl-text-input readonly value="${pixels_per_mm.toFixed(3)}" suffix="px"></gl-text-input>
                </gl-field>
                <gl-field label="Flip Y">
                    <gl-text-input readonly value="${flip_y ? "yes" : "no"}"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }
    private _renderDetectionOptions({ light_sensitivity, diameter }: MeasureNozzleXYOptions) {
        return html` <gl-panel slot="sidebar" title="Options" icon="settings">
            <form @change=${this._handleDetectionOptionsChange} @submit=${(e: Event) => e.preventDefault()}>
                <gl-stack>
                    <gl-field label="Light sensitivity">
                        <gl-slider
                            name="light_sensitivity"
                            min="0"
                            max="2"
                            value="${live(light_sensitivity.toFixed(2))}"
                            step="0.01"></gl-slider>
                    </gl-field>
                    <gl-field label="Diameter">
                        <gl-text-input
                            name="diameter"
                            type="number"
                            min="0"
                            max="100"
                            suffix="mm"
                            value="${live(diameter.toFixed(2))}"></gl-text-input>
                    </gl-field>
                </gl-stack>
            </form>
        </gl-panel>`;
    }

    private async _handleDetectionOptionsChange(e: Event) {
        const form = (e.target as HTMLElement).closest("form");
        if (!form || !form.reportValidity) {
            return;
        }
        const formData = getFormData(form, { convertNumbers: true });

        const options = { diameter: 1, light_sensitivity: 0.5, ...formData };

        await store.get().adjustOptions(options);
    }
}
