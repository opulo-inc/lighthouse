/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/components/cameras";
import "@glimmer/dogfood/components/host-error";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import "@glimmer/dogfood/wizards/components/jogger";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements";
import { element, hold, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import type {} from "./schema";
import { actions, type Flow, isBusy, type NozzleOptions, store, type Vec3 } from "./store";

@element
export class PfSecondaryNozzle extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.select((flow) => flow))
    accessor _flow!: Flow;

    @watch(isBusy)
    accessor _isBusy!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                action: actions.skip,
                variant: "accent",
            },
            continue: {
                action: actions.measure,
                variant: "primary",
            },
            retry: {
                action: actions.measure,
            },
            confirmManual: {
                action: actions.confirmManual,
                label: "Manual",
                variant: "danger",
            },
            confirmMeasured: {
                action: actions.confirmMeasured,
                label: "Confirm",
                variant: "success",
            },
        },
        {
            busy: () => isBusy.get(),
        },
    );

    protected override render(): unknown {
        const {
            _flow: { state, name, position, initial_offset, offset, options },
            _buttons,
        } = this;

        const cameraPart = this._renderCamera();

        const infoPart = this._renderInfo(name, state == "measured", initial_offset, offset);

        const optionsPart = this._renderDetectionOptions(options);

        const positionXY: [number, number] = [position[0], position[1]];

        const joggerPart = html`<df-jogger-xy
            slot="sidebar"
            .position=${positionXY}
            .adjustPosition=${actions.adjustPosition}
            name="head"></df-jogger-xy>`;

        const parts = {
            initial: html`<p>initializing...</p>`,
            started: [
                html`<p>
                    Ready to check the secondary nozzle offset. Ensure that the machine is clear and click continue to
                    move the <code>${name}</code> nozzle to the homing fiducial, or skip to use the current offset.
                </p>`,
                html` <gl-center>
                    <gl-panel label="Secondary nozzle">
                        <gl-stack>
                            <gl-field label="Name">
                                <gl-text-input readonly value="${name}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Offset">
                                <label for="x">X</label>
                                <gl-text-input
                                    name="x"
                                    readonly
                                    value="${Formatters.mm(initial_offset[0])}"></gl-text-input>
                                <label for="y">Y</label>
                                <gl-text-input
                                    name="y"
                                    readonly
                                    value="${Formatters.mm(initial_offset[1])}"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>
                </gl-center>`,
                _buttons.skip(),
                _buttons.continue(),
            ],
            moving_to_reference: html`<p>Moving the <code>${name}</code> nozzle over the bottom camera...</p>`,
            moved_to_reference: html`<p>Moved to bottom camera, starting measurement...</p>`,
            measuring: [html`<p>Measuring nozzle...</p>`, cameraPart, infoPart],
            measured: [
                html`<p>
                    Nozzle measured, double check that the <code>${name}</code> nozzle is centered and adjust or confirm
                    to continue.
                </p>`,
                _buttons.retry(),
                _buttons.confirmMeasured(),
                cameraPart,
                infoPart,
                optionsPart,
                joggerPart,
            ],
            failed: [
                html`<p>
                    Failed to measure the nozzle, adjust position and options and retry or manually align the
                    <code>${name}</code> nozzle to the center of the camera to continue.
                </p>`,
                _buttons.confirmManual(),
                _buttons.retry(),
                cameraPart,
                infoPart,
                optionsPart,
                joggerPart,
            ],
            modified: [
                html`<p>
                    Adjust position and options and either retry measurement or manually align the
                    <code>${name}</code> nozzle to the center of the camera to continue.
                </p>`,
                _buttons.confirmManual(),
                _buttons.retry(),
                cameraPart,
                infoPart,
                optionsPart,
                joggerPart,
            ],
            done: html`<p>Done!</p>`,
        }[state];

        return html`<df-step-layout label="Secondary nozzle"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout> `;
    }

    private _renderCamera() {
        const { result, state } = this._flow;

        const showVision = state == "measured";

        return html`<df-cameras
            slot="camera"
            show-bottom
            show-vision
            .visionResult=${result}
            selected=${showVision ? "vision" : "bottom"}>
        </df-cameras>`;
    }

    private _renderInfo(name: string, isDetected: boolean, [ix, iy, iz]: Vec3, [x, y, z]: Vec3) {
        const error = this._flow.result?.error;

        return html`<gl-panel slot="sidebar" label="Secondary nozzle" icon="${isDetected ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="Name">
                    <gl-text-input readonly value="${name}"></gl-text-input>
                </gl-field>
                <gl-field label="Initial offset">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(ix)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(iy)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="${isDetected ? "Measured" : "Current"} offset">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(x)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(y)}" suffix="mm"></gl-text-input>
                </gl-field>
                ${error ? html`<gl-host-error .label=${error.message} .error=${error.error}></gl-host-error>` : nothing}
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter }: NozzleOptions) {
        const canUpdateValues = !this._isBusy;

        return html` <gl-panel slot="sidebar" label="Detection options" icon="settings">
            <form @change=${this._handleDetectionOptionsChange} @submit=${(e: Event) => e.preventDefault()}>
                <gl-stack>
                    <gl-field label="Light sensitivity">
                        <gl-slider
                            name="light_sensitivity"
                            min="0"
                            max="2"
                            value="${hold(light_sensitivity.toFixed(2), canUpdateValues)}"
                            step="0.01"></gl-slider>
                        <gl-icon slot="label-addons" spin ?hidden=${canUpdateValues}></gl-icon>
                    </gl-field>
                    <gl-field label="Diameter">
                        <gl-text-input
                            name="diameter"
                            type="number"
                            min="0"
                            max="100"
                            step="0.01"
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

        const currentOptions = this._flow.options;

        const options = { ...currentOptions, ...formData };

        return await actions.adjustOptions(options);
    }
}
