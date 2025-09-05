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

import type { NozzleXYMeasureError } from "../common/measure-nozzle-workflow";
import { store, type CheckSecondaryNozzleState, type NozzleXY, type NozzleXYMeasureOptions } from "./store";

@element
export class DfCheckSecondaryNozzle extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _state = useSelector(
        this,
        store.select(({ state, result, pending, name, jogger, lastActionWasMeasure }) => ({
            state,
            result,
            pending,
            name,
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
            name: "continue",
            action: "start",
        },
        manual: {
            action: "confirm",
            variant: "danger",
        },
        measure: {
            action: "measure",
        },
        confirm: {
            action: "confirm",
            variant: "success",
        },
    });

    protected override render(): unknown {
        const { state, result, pending, name, jogger, lastActionWasMeasure } = this._state.get();
        const buttons = this._buttons.render;

        const cameraPart = this._renderCamera(lastActionWasMeasure, result?.error);
        const sidebarParts = [
            this._renderPending(state, pending, "sidebar"),
            html`<df-jogger
                slot="sidebar"
                .jogger=${jogger}
                .adjustPosition=${store.get().adjustPosition}
                name="${name} nozzle"></df-jogger>`,
            this._renderDetectionOptions(pending.options),
        ];

        const parts = {
            initial: [
                html`<p>The secondary nozzle offset has already been calibrated, would you like to re-calibrate?</p>`,
                this._renderPending(state, pending, ""),
                buttons({ skip: true, start: true }),
            ],
            pending: [
                html`<p>Check the secondary nozzle and either retry measurement or manually set the position.</p>`,
                sidebarParts,
                cameraPart,
                buttons({ manual: true, measure: true, confirm: false }),
            ],
            measuring: [
                html`<p>Measuring...</p>`,
                sidebarParts,
                cameraPart,
                buttons({ manual: false, measure: false, confirm: false }),
            ],
            measured: [
                html`<p>Ensure the secondary nozzle is in the center of the camera.</p>`,
                sidebarParts,
                cameraPart,
                buttons({ manual: false, measure: true, confirm: true }),
            ],
            confirmed: nothing,
            skipped: nothing,
        }[state];

        return html` <df-step-layout title="Secondary nozzle">${parts}</df-step-layout> `;
    }

    private _renderCamera(lastActionWasMeasure: boolean, error?: NozzleXYMeasureError | null) {
        return html`<df-camera-preview
            slot="camera"
            show-bottom
            show-vision
            selected=${lastActionWasMeasure ? "vision" : "bottom"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderPending(
        state: CheckSecondaryNozzleState,
        { name, position: [x, y] }: NozzleXY,
        slot: "sidebar" | "",
    ) {
        const isDetected = state == "measured";

        return html`<gl-panel slot=${slot} part="pending" title="Nozzle" icon="${isDetected ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="Name">
                    <gl-text-input readonly value="${name}"></gl-text-input>
                </gl-field>
                <gl-field label="X">
                    <gl-text-input readonly value="${x.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Y">
                    <gl-text-input readonly value="${y.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter }: NozzleXYMeasureOptions) {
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
