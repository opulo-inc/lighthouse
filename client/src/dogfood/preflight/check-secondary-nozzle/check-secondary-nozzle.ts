/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, hold, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import { BusyKeeper } from "@glimmer/dogfood/common/busy-keeper";
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";

import "../../components/host-error";
import "../components/camera-preview";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import Formatters from "@glimmer/dogfood/common/formatters";
import type { JoggerXY } from "../common/jogger";
import type { MeasureNozzleOptions } from "../common/measure-nozzle-options";
import type { MeasureError, XYMeasurementResult } from "../common/measurement-schema";
import { cancelButtonDefinition, makeButtons } from "../components/buttons";
import type { CheckSecondaryNozzle } from "./schema";
import { actions, store } from "./store";

@element
export class DfCheckSecondaryNozzle extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.select(({ check: { state } }) => state))
    accessor _state!: CheckSecondaryNozzle["state"];

    @watch(store.select(({ check: { name } }) => name))
    accessor _name!: string;

    @watch(store.select(({ check: { reference_position } }) => reference_position))
    accessor _referencePosition!: Vec3;

    @watch(store.select(({ check: { initial_position: rough_position } }) => rough_position))
    accessor _initialPosition!: Vec2;

    @watch(store.select(({ check: { initial_offset } }) => initial_offset))
    accessor _initialOffset!: Vec3;

    @watch(store.select(({ check: { position } }) => position))
    accessor _position!: Vec2;

    @watch(store.select(({ check: { offset } }) => offset))
    accessor _offset!: Vec3;

    @watch(store.select(({ check: { options } }) => options))
    accessor _options!: MeasureNozzleOptions;

    @watch(store.select(({ check: { result } }) => result))
    accessor _result!: XYMeasurementResult | null;

    @watch(store.leaves.jogger)
    accessor _jogger!: JoggerXY;

    @watch(store.leaves.busy)
    accessor _isBusy!: boolean;

    private _busyKeeper = new BusyKeeper(this, { onBusy: false, onIdle: true });

    private _buttons = makeButtons(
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
            cancel: cancelButtonDefinition(actions.cancel),
        },
        () => this._isBusy,
    );

    protected override render(): unknown {
        const { _state, _name, _result, _jogger, _initialOffset, _offset, _options, _buttons } = this;

        const cameraPart = this._renderCamera(_state == "measured", _result?.error);

        const infoPart = this._renderInfo(_name, _state == "measured", _initialOffset, _offset);

        const optionsPart = this._renderDetectionOptions(_options);

        const joggerPart = html`<df-jogger-xy
            slot="sidebar"
            .jogger=${_jogger}
            .adjustPosition=${actions.adjustPosition}
            name="head"></df-jogger-xy>`;

        const parts = {
            initial: html`<p>initializing...</p>`,
            prepared: [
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

        return html`<df-step-layout title="Secondary nozzle">
            ${_buttons.cancel()} ${_buttons.busyIndicator()} ${parts}
        </df-step-layout> `;
    }

    private _renderCamera(showVision: boolean, error?: MeasureError | null) {
        return html`<df-camera-preview slot="camera" show-top show-vision selected=${showVision ? "vision" : "bottom"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderInfo(name: string, isDetected: boolean, [ix, iy, iz]: Vec3, [x, y, z]: Vec3) {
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
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter }: MeasureNozzleOptions) {
        const canUpdateValues = this._busyKeeper.isIdle;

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

        return await this._busyKeeper.track(actions.adjustOptions(options));
    }
}
