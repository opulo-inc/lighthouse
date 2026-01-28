/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import { hostStore } from "@glimmer/dogfood/stores";
import { GlimmerElement } from "@glimmer/elements";
import { element, hold, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import "../../components/host-error";
import type { MeasureError, NozzleOptions, ScalarResult, XYResult } from "../common/measurement";
import { defineButtons } from "../components/buttons";
import "../components/camera-preview";
import { baseStepStyles } from "../components/step-layout";

import type { Check } from "./schema";
import { actions, promises, store } from "./store";

@element
export class PfBottomCamera extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.initial_position)
    accessor _initialPosition!: Vec3;

    @watch(store.leaves.initial_pixels_per_mm)
    accessor _initialPixelsPerMM!: number;

    @watch(store.leaves.position)
    accessor _position!: Vec3;

    @watch(store.leaves.pixels_per_mm)
    accessor _pixelsPerMM!: number;

    @watch(store.leaves.options)
    accessor _options!: NozzleOptions;

    @watch(store.leaves.position_result)
    accessor _positionResult!: XYResult | null;

    @watch(store.leaves.pixels_per_mm_result)
    accessor _pixelsPerMMResult!: ScalarResult | null;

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
            start: {
                action: actions.moveToInitial,
                variant: "accent",
            },
            confirmMeasuredPosition: {
                action: actions.confirmMeasuredPosition,
                title: "Confirm",
                variant: "success",
            },
            confirmManualPosition: {
                action: actions.confirmManualPosition,
                title: "Manual",
                variant: "danger",
            },
            retryMeasurePosition: {
                action: actions.measurePosition,
                title: "Retry",
            },
            confirmMeasuredPixelsPerMM: {
                action: actions.confirmMeasuredPixelsPerMM,
                title: "Confirm",
                variant: "success",
            },
            confirmManualPixelsPerMM: {
                action: actions.confirmManualPixelsPerMM,
                title: "Keep",
                variant: "danger",
            },
            retryMeasurePixelsPerMM: {
                action: actions.measurePixelsPerMM,
                title: "Retry",
            },
        },
        {
            busy: () => this._hostBusy,
        },
    );

    override render() {
        const {
            _state,
            _initialPosition,
            _position,
            _pixelsPerMM,
            _initialPixelsPerMM,
            _options,
            _positionResult,
            _pixelsPerMMResult,
            _buttons,
        } = this;

        const cameraPart = this._renderCamera(
            ["position_measured", "position_failed", "pixels_per_mm_measured", "pixels_per_mm_failed"].includes(_state),
            _state.startsWith("position") ? _positionResult?.error : _pixelsPerMMResult?.error,
        );

        const optionsPart = this._renderDetectionOptions(_options);

        const joggerPart = html`<df-jogger-xy
            slot="sidebar"
            .position=${_position.slice(0, 2) as Vec2}
            .adjustPosition=${actions.adjustPosition}
            name="head"></df-jogger-xy>`;

        const parts = {
            initial: html`<p>initializing...</p>`,
            started: [
                html`<p>
                    Ready to check the bottom camera position and pixels/mm. Ensure that the machine is clear and click
                    continue to start measuring, or skip to use the current position and pixels/mm.
                </p>`,
                html`<gl-panel title="Bottom camera">
                    <gl-stack>
                        <gl-field label="Position">
                            <label for="x">X</label>
                            <gl-text-input
                                name="x"
                                readonly
                                value="${Formatters.mm(_initialPosition[0])}"></gl-text-input>
                            <label for="y">Y</label>
                            <gl-text-input
                                name="y"
                                readonly
                                value="${Formatters.mm(_initialPosition[1])}"></gl-text-input>
                            <label for="z">Z</label>
                            <gl-text-input
                                name="z"
                                readonly
                                value="${Formatters.mm(_initialPosition[2])}"
                                suffix="mm"></gl-text-input>
                        </gl-field>
                        <gl-field label="Pixels/mm">
                            <gl-text-input
                                name="x"
                                readonly
                                value="${Formatters.mm(_initialPixelsPerMM)}"></gl-text-input>
                        </gl-field>
                    </gl-stack>
                </gl-panel>`,
                _buttons.start(),
                _buttons.skip(),
            ],
            moving_to_initial: html`<p>Moving to rough camera position...</p>`,
            moved_to_initial: html`<p>Moved to rough position, starting measurement...</p>`,
            measuring_position: [
                html`<p>Measuring position...</p>`,
                cameraPart,
                this._renderPositionInfo(false, _initialPosition, _position),
            ],
            position_measured: [
                html`<p>
                    Position measured, double check that the primary nozzle is centered and adjust or confirm to
                    continue.
                </p>`,
                cameraPart,
                this._renderPositionInfo(true, _initialPosition, _position),
                optionsPart,
                joggerPart,
                _buttons.retryMeasurePosition(),
                _buttons.confirmMeasuredPosition(),
            ],
            position_failed: [
                html`<p>
                    Failed to measure position using nozzle, adjust position and options and retry or manually align the
                    nozzle to the center of the camera to continue.
                </p>`,
                cameraPart,
                this._renderPositionInfo(false, _initialPosition, _position),
                optionsPart,
                joggerPart,
                _buttons.confirmManualPosition(),
                _buttons.retryMeasurePosition(),
            ],
            position_modified: [
                html`<p>
                    Adjust position and options and either retry measurement or manually align the nozzle to the center
                    of the camera to continue.
                </p>`,
                cameraPart,
                this._renderPositionInfo(false, _initialPosition, _position),
                optionsPart,
                joggerPart,
                _buttons.confirmManualPosition(),
                _buttons.retryMeasurePosition(),
            ],
            position_confirmed: html`<p>Position confirmed, preparing to measure pixels/mm...</p>`,
            measuring_pixels_per_mm: [
                html`<p>Measuring pixels/mm...</p>`,
                cameraPart,
                this._renderPixelsPerMMInfo(false, _initialPixelsPerMM, _pixelsPerMM),
            ],
            pixels_per_mm_measured: [
                html`<p>Pixels/mm measured, double check and retry or confirm to continue.</p>`,
                cameraPart,
                this._renderPixelsPerMMInfo(true, _initialPixelsPerMM, _pixelsPerMM),
                _buttons.retryMeasurePixelsPerMM(),
                _buttons.confirmMeasuredPixelsPerMM(),
            ],
            pixels_per_mm_failed: [
                html`<p>Failed to measure pixels/mm, retry or choose to keep current setting to continue.</p>`,
                cameraPart,
                this._renderPixelsPerMMInfo(false, _initialPixelsPerMM, _pixelsPerMM),
                _buttons.confirmManualPixelsPerMM(),
                _buttons.retryMeasurePixelsPerMM(),
            ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html`<df-step-layout title="Bottom camera"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout>`;
    }

    private _renderCamera(showVision: boolean, error?: MeasureError | null) {
        return html`<df-camera-preview
            slot="camera"
            show-bottom
            show-vision
            selected=${showVision ? "vision" : "bottom"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderPositionInfo(isDetected: boolean, [ix, iy, iz]: Vec3, [x, y, z]: Vec3) {
        return html`<gl-panel slot="sidebar" title="Bottom camera" icon="${isDetected ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="Initial position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(ix)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(iy)}"></gl-text-input>
                    <label for="Z">Z</label>
                    <gl-text-input name="z" readonly value="${Formatters.mm(iz)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Measured position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(x)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(y)}"></gl-text-input>
                    <label for="Z">Z</label>
                    <gl-text-input name="z" readonly value="${Formatters.mm(z)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }

    private _renderPixelsPerMMInfo(isDetected: boolean, initial: number, current: number) {
        return html`<gl-panel slot="sidebar" title="Bottom camera" icon="${isDetected ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="Initial pixels/mm">
                    <gl-text-input name="initial" readonly value="${Formatters.mm(initial)}"></gl-text-input>
                </gl-field>
                <gl-field label="Measured pixels/mm">
                    <gl-text-input name="initial" readonly value="${Formatters.mm(current)}"></gl-text-input>
                </gl-field>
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
