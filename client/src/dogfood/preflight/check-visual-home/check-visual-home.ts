/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, hold, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import "../../components/host-error";
import "../components/camera-preview";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import { BusyKeeper } from "@glimmer/dogfood/common/busy-keeper";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { emptyMeasureFiducialOptions } from "../common/fiducials";
import type { JoggerXY } from "../common/jogger";
import { cancelButtonDefinition, makeButtons } from "../components/buttons";
import type { CheckVisualHome, MeasureError, MeasureFiducialOptions, XYMeasurementResult } from "./schema";
import { actions, store } from "./store";

@element
export class DfCheckVisualHome extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.select(({ check: { state } }) => state))
    accessor _state!: CheckVisualHome["state"];

    @watch(store.select(({ check: { is_optional } }) => is_optional))
    accessor _isOptional!: boolean;

    @watch(store.select(({ check: { result } }) => result))
    accessor _result!: XYMeasurementResult;

    @watch(store.select(({ check: { initial_position: rough_position } }) => rough_position))
    accessor _initialPosition!: Vec2;

    @watch(store.select(({ check: { position } }) => position))
    accessor _position!: Vec2;

    @watch(store.select(({ check: { options } }) => options))
    accessor _options!: MeasureFiducialOptions;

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
        const {
            _state: state,
            _isOptional: isOptional,
            _result: result,
            _jogger: jogger,
            _initialPosition: initialPosition,
            _position: position,
            _options: options,
            _buttons: buttons,
        } = this;

        const sidebarParts = [
            this._renderInfo(state == "measured", initialPosition, position),
            this._renderDetectionOptions(options),
            html`<df-jogger-xy
                slot="sidebar"
                .jogger=${jogger}
                .adjustPosition=${actions.adjustPosition}
                name="head"></df-jogger-xy>`,
        ];

        const cameraPart = this._renderCamera(state == "measured" || state == "errored", result?.error);

        const parts = {
            initial: html`<p>initializing...</p>`,
            prepared: isOptional
                ? [
                      html`<p>
                          The machine has already been visually homed. Would you like to perform this again or skip?
                      </p>`,
                      buttons.redo(),
                      buttons.skip(),
                  ]
                : [html`<p>Ensure machine is clear and click continue to start visual homing.</p>`, buttons.continue()],
            moving_to_start: html`<p>Moving to rough homing fiducial position...</p>`,
            moved_to_start: html`<p>Moved to rough position, starting measurement...</p>`,
            measuring: html`<p>Measuring homing fiducial...</p>`,
            measured: [
                html`<p>
                    Visual homing complete, double check that the homing fiducial is centered and adjust or confirm to
                    continue.
                </p>`,
                buttons.retry(),
                buttons.confirmMeasured(),
                cameraPart,
                ...sidebarParts,
            ],
            errored: [
                html`<p>
                    Visual homing failed, adjust position and options and retry homing or manually align the homing
                    fiducial to continue.
                </p>`,
                buttons.confirmManual(),
                buttons.retry(),
                cameraPart,
                ...sidebarParts,
            ],
            modified: [
                html`<p>
                    Adjust position and options and either retry homing or confirm the position manually to continue.
                </p>`,
                buttons.confirmManual(),
                buttons.retry(),
                cameraPart,
                ...sidebarParts,
            ],
            done: html`<p>Done!</p>`,
        }[state];

        return html`<df-step-layout title="Visual home">
            ${buttons.cancel()} ${buttons.busyIndicator()} ${parts}
        </df-step-layout> `;
    }

    private _renderCamera(showVision: boolean, error?: MeasureError | null) {
        return html`<df-camera-preview slot="camera" show-top show-vision selected=${showVision ? "vision" : "top"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderInfo(isDetected: boolean, initialPosition: Vec2 | null, position: Vec2 | null) {
        const [rx, ry] = initialPosition ?? [0, 0];
        const [x, y] = position ?? [0, 0];
        return html`<gl-panel slot="sidebar" title="Visual home" icon="${isDetected ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="Initial position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(rx)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(ry)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Measured position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(x)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(y)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter, margin }: MeasureFiducialOptions) {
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
                    <gl-field label="Margin">
                        <gl-slider
                            name="margin"
                            min="0"
                            max="1"
                            value="${hold(margin.toFixed(2), canUpdateValues)}"
                            step="0.01"></gl-slider>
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

        return await this._busyKeeper.track(actions.adjustOptions(options));
    }
}
