/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import "@glimmer/dogfood/components/cameras";
import "@glimmer/dogfood/components/host-error";
import { hostStore } from "@glimmer/dogfood/stores";
import { GlimmerElement } from "@glimmer/elements";
import { element, hold, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import type { NozzleOptions, XYResult } from "../common/measurement";
import { defineButtons } from "../components/buttons";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import type { Check } from "./schema";
import { actions, promises, store } from "./store";

@element
export class PfSecondaryNozzle extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.name)
    accessor _name!: string;

    @watch(store.leaves.reference_position)
    accessor _referencePosition!: Vec3;

    @watch(store.leaves.initial_position)
    accessor _initialPosition!: Vec2;

    @watch(store.leaves.initial_offset)
    accessor _initialOffset!: Vec3;

    @watch(store.leaves.position)
    accessor _position!: Vec2;

    @watch(store.leaves.offset)
    accessor _offset!: Vec3;

    @watch(store.leaves.options)
    accessor _options!: NozzleOptions;

    @watch(store.leaves.result)
    accessor _result!: XYResult | null;

    @watch(hostStore.leaves.busy)
    accessor _hostBusy!: boolean;

    @watch(promises.leaves.busy)
    accessor _promisesBusy!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                action: actions.skip,
                variant: "secondary",
            },
            redo: {
                action: actions.measure,
                variant: "accent",
            },
            continue: {
                action: actions.measure,
            },
            retry: {
                action: actions.measure,
            },
            confirmManual: {
                action: actions.confirmManual,
                title: "Manual",
                variant: "danger",
            },
            confirmMeasured: {
                action: actions.confirmMeasured,
                title: "Confirm",
                variant: "success",
            },
        },
        {
            busy: () => this._hostBusy,
        },
    );

    protected override render(): unknown {
        const { _state, _name, _position, _initialOffset, _offset, _options, _buttons } = this;

        const cameraPart = this._renderCamera();

        const infoPart = this._renderInfo(_name, _state == "measured", _initialOffset, _offset);

        const optionsPart = this._renderDetectionOptions(_options);

        const joggerPart = html`<df-jogger-xy
            slot="sidebar"
            .position=${_position}
            .adjustPosition=${actions.adjustPosition}
            name="head"></df-jogger-xy>`;

        const parts = {
            initial: html`<p>initializing...</p>`,
            started: [
                html`<p>
                    Ready to check the secondary nozzle offset. Ensure that the machine is clear and click continue to
                    move the <code>${_name}</code> nozzle to the homing fiducial, or skip to use the current offset.
                </p>`,
                html`<gl-panel title="Secondary nozzle">
                    <gl-stack>
                        <gl-field label="Name">
                            <gl-text-input readonly value="${_name}"></gl-text-input>
                        </gl-field>
                        <gl-field label="Offset">
                            <label for="x">X</label>
                            <gl-text-input
                                name="x"
                                readonly
                                value="${Formatters.mm(_initialOffset[0])}"></gl-text-input>
                            <label for="y">Y</label>
                            <gl-text-input
                                name="y"
                                readonly
                                value="${Formatters.mm(_initialOffset[1])}"></gl-text-input>
                        </gl-field>
                    </gl-stack>
                </gl-panel>`,
                _buttons.skip(),
                _buttons.continue(),
            ],
            moving_to_reference: html`<p>Moving the <code>${_name}</code> nozzle over the bottom camera...</p>`,
            moved_to_reference: html`<p>Moved to bottom camera, starting measurement...</p>`,
            measuring: [html`<p>Measuring nozzle...</p>`, cameraPart, infoPart],
            measured: [
                html`<p>
                    Nozzle measured, double check that the <code>${_name}</code> nozzle is centered and adjust or
                    confirm to continue.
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
                    <code>${_name}</code> nozzle to the center of the camera to continue.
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
                    <code>${_name}</code> nozzle to the center of the camera to continue.
                </p>`,
                _buttons.confirmManual(),
                _buttons.retry(),
                cameraPart,
                infoPart,
                optionsPart,
                joggerPart,
            ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html`<df-step-layout title="Secondary nozzle"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout> `;
    }

    private _renderCamera() {
        const { _result, _state } = this;

        const showVision = _state == "measured";

        return html`<df-cameras
            slot="camera"
            show-bottom
            show-vision
            .visionResult=${_result}
            selected=${showVision ? "vision" : "bottom"}>
        </df-cameras>`;
    }

    private _renderInfo(name: string, isDetected: boolean, [ix, iy, iz]: Vec3, [x, y, z]: Vec3) {
        const error = this._result?.error;

        return html`<gl-panel slot="sidebar" title="Secondary nozzle" icon="${isDetected ? "mystery" : "edit"}">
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
                ${error ? html`<gl-host-error title=${error.message} .error=${error.error}></gl-host-error>` : nothing}
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter }: NozzleOptions) {
        const canUpdateValues = !this._promisesBusy;

        return html` <gl-panel slot="sidebar" title="Detection options" icon="settings">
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

        const options = { ...this._options, ...formData };

        return await actions.adjustOptions(options);
    }
}
