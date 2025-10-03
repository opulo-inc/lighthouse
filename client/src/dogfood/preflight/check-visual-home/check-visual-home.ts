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
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import {
    emptyMeasureFiducialOptions,
    store,
    type CheckVisualHomeState,
    type MeasureError,
    type MeasureFiducialOptions,
    type PendingVisualHome,
} from "./store";

@element
export class DfCheckVisualHome extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _state = useSelector(
        this,
        store.select(({ state, pending, result, jogger, lastActionWasMeasure }) => ({
            state,
            pending,
            result,
            jogger,
            lastActionWasMeasure,
        })),
    );

    private _buttons = new Buttons(this, store, {
        skip: {
            action: "skip",
            variant: "secondary",
        },
        start: {
            action: "prepare",
            name: "continue",
        },
        manual: {
            action: "confirm",
            variant: "danger",
        },
        measure: {
            action: "measure",
            variant: "secondary",
        },
        confirm: {
            action: "confirm",
            variant: "success",
        },
    });

    protected override render(): unknown {
        const { state, pending, result, jogger, lastActionWasMeasure } = this._state.get();
        const buttons = this._buttons.render;

        const sidebarParts = [
            this._renderPending(state, pending),
            html`<df-jogger-xy
                slot="sidebar"
                .jogger=${jogger}
                .adjustPosition=${store.get().adjustPosition}
                name="head"></df-jogger-xy>`,
            this._renderDetectionOptions(pending.options),
        ];
        const cameraPart = this._renderCamera(lastActionWasMeasure, result?.error);

        const parts = {
            initial: [
                html`<p>The machine has already been visually homed, would you like to re-do it?</p>`,
                buttons({ skip: true, start: true }),
            ],
            preparing: [html`<p>Moving to visual home fiducial...</p>`, buttons({ skip: false, start: false })],
            pending: [
                html`<p>
                    Check the homing fiducial and either retry measurement or manually set the visual home position.
                </p>`,
                buttons({ manual: true, measure: true, confirm: false }),
                cameraPart,
                ...sidebarParts,
            ],
            measuring: [
                html`<p>Homing...</p>`,
                buttons({ manual: false, measure: false, confirm: false }),
                cameraPart,
                ...sidebarParts,
            ],
            measured: [
                html`<p>Visual homing complete, double check that the homing fiducial is centered.</p>`,
                buttons({ manual: false, measure: true, confirm: true }),
                cameraPart,
                ...sidebarParts,
            ],
            confirmed: nothing,
            skipped: nothing,
        }[state];

        return html` <df-step-layout title="Visual home"> ${parts} </df-step-layout> `;
    }

    private _renderCamera(lastActionWasMeasure: boolean, error?: MeasureError | null) {
        return html`<df-camera-preview
            slot="camera"
            show-top
            show-vision
            selected=${lastActionWasMeasure ? "vision" : "top"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderPending(state: CheckVisualHomeState, { position: [x, y] }: PendingVisualHome) {
        const isDetected = state == "measured";

        return html`<gl-panel slot="sidebar" title="Visual home" icon="${isDetected ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="X">
                    <gl-text-input readonly value="${x.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Y">
                    <gl-text-input readonly value="${y.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter }: MeasureFiducialOptions) {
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

    private async _handleDetectionOptionsChange({ target }: Event) {
        const form = (target as HTMLElement).closest("form");
        if (!form || !form.reportValidity) {
            return;
        }
        const formData = getFormData(form, { convertNumbers: true });

        const options = { ...emptyMeasureFiducialOptions(), ...formData };

        await store.get().adjustOptions(options);
    }
}
