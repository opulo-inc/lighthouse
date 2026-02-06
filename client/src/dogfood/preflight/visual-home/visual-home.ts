/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, hold, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { hostStore } from "@glimmer/dogfood/stores";

import "../../components/host-error";
import type { FiducialOptions, XYResult } from "../common/measurement";
import { defineButtons } from "../components/buttons";
import "../components/camera-preview";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import type { Check } from "./schema";
import { actions, promises, store } from "./store";

@element
export class PfVisualHome extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(store.leaves.result)
    accessor _result!: XYResult | null;

    @watch(store.leaves.position)
    accessor _position!: Vec2;

    @watch(store.leaves.initial_position)
    accessor _initialPosition!: Vec2;

    @watch(store.leaves.measured_position)
    accessor _measuredPosition!: Vec2;

    @watch(store.leaves.options)
    accessor _options!: FiducialOptions;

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
        const { _state, _isOptional, _result, _initialPosition, _measuredPosition, _position, _options, _buttons } =
            this;

        const sidebarParts = [
            this._renderInfo(_state == "measured", _position, _initialPosition, _measuredPosition),
            this._renderDetectionOptions(_options),
            html`<df-jogger-xy
                slot="sidebar"
                .position=${_position}
                .adjustPosition=${actions.adjustPosition}
                name="head"></df-jogger-xy>`,
        ];

        const cameraPart = this._renderCamera(_state == "measured" || _state == "failed", _result);

        const parts = {
            initial: html`<p>Initializing...</p>`,
            started: _isOptional
                ? [
                      html`<p>
                          The machine has already been visually homed. Would you like to perform this again or skip?
                      </p>`,
                      _buttons.redo(),
                      _buttons.skip(),
                  ]
                : [
                      html`<p>Ensure machine is clear and click continue to start visual homing.</p>`,
                      _buttons.continue(),
                  ],
            moving_to_initial: html`<p>Moving to rough homing fiducial position...</p>`,
            moved_to_initial: html`<p>Moved to rough position, starting measurement...</p>`,
            measuring: html`<p>Measuring homing fiducial...</p>`,
            measured: [
                html`<p>
                    Visual homing complete, double check that the homing fiducial is centered and adjust or confirm to
                    continue.
                </p>`,
                _buttons.retry(),
                _buttons.confirmMeasured(),
                cameraPart,
                ...sidebarParts,
            ],
            failed: [
                html`<p>
                    Visual homing failed, adjust position and options and retry homing or manually align the homing
                    fiducial to continue.
                </p>`,
                _buttons.confirmManual(),
                _buttons.retry(),
                cameraPart,
                ...sidebarParts,
            ],
            modified: [
                html`<p>
                    Adjust position and options and either retry homing or confirm the position manually to continue.
                </p>`,
                _buttons.confirmManual(),
                _buttons.retry(),
                cameraPart,
                ...sidebarParts,
            ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html`<df-step-layout title="Visual home"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout> `;
    }

    private _renderCamera(showVision: boolean, result: XYResult | null) {
        const error = result?.error;
        const imageUrl = result?.value?.image_url;

        return html`<df-camera-preview
            slot="camera"
            show-top
            show-vision
            vision-image-url=${imageUrl ?? ""}
            selected=${showVision ? "vision" : "top"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderInfo(
        isDetected: boolean,
        position: Vec2 | null,
        initialPosition: Vec2 | null,
        measuredPosition: Vec2 | null,
    ) {
        const [ix, iy] = initialPosition ?? [0, 0];
        const [mx, my] = measuredPosition ?? [0, 0];
        const [x, y] = position ?? [0, 0];
        return html`<gl-panel slot="sidebar" title="Visual home" icon="${isDetected ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="Initial position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(ix)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(iy)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Measured position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(mx)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(my)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(x)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(y)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter, margin }: FiducialOptions) {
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

        const options = { ...this._options, ...formData };

        return await actions.adjustOptions(options);
    }
}
