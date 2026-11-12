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

import type { FiducialOptions } from "./schema";
import { actions, type Flow, isBusy, store } from "./store";

@element
export class PfVisualHome extends GlimmerElement {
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
            _flow: { state, is_optional, position, options },
            _buttons,
        } = this;

        const sidebarParts = [
            this._renderInfo(),
            this._renderDetectionOptions(options),
            html`<df-jogger-xy
                slot="sidebar"
                .position=${position}
                .adjustPosition=${actions.adjustPosition}
                name="head"></df-jogger-xy>`,
        ];

        const cameraPart = this._renderCamera();

        const parts = {
            initial: html`<p>Initializing...</p>`,
            started: is_optional
                ? [
                      html`<p>
                          The machine has already been visually homed. Would you like to perform this again or skip?
                      </p>`,
                      _buttons.skip(),
                      _buttons.continue(),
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
        }[state];

        return html`<df-step-layout label="Visual home"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout> `;
    }

    private _renderCamera() {
        const { state, result } = this._flow;
        const showVision = state == "measured" || state == "failed";

        return html`<df-cameras
            slot="camera"
            show-top
            show-vision
            .visionResult=${result}
            selected=${showVision ? "vision" : "top"}>
        </df-cameras>`;
    }

    private _renderInfo() {
        const { state, result, position, initial_position, measured_position } = this._flow;
        const isDetected = state == "measured";
        const [ix, iy] = initial_position ?? [0, 0];
        const [mx, my] = measured_position ?? [0, 0];
        const [x, y] = position ?? [0, 0];

        const errorPart = result?.error
            ? html`<gl-host-error .label=${result.error.message} .error=${result.error.error}></gl-host-error>`
            : nothing;

        return html`<gl-panel slot="sidebar" label="Visual home" icon="${isDetected ? "mystery" : "edit"}">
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
                ${errorPart}
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter, margin }: FiducialOptions) {
        const canUpdateValues = !this._isBusy;

        return html` <gl-panel slot="sidebar" label="Detection options" icon="settings">
            <gl-icon slot="actions" spin ?hidden=${canUpdateValues}></gl-icon>
            <form @change=${this._handleDetectionOptionsChange} @submit=${(e: Event) => e.preventDefault()}>
                <gl-stack>
                    <gl-field label="Light sensitivity">
                        <gl-slider
                            name="light_sensitivity"
                            min="0"
                            max="2"
                            value="${hold(light_sensitivity.toFixed(2), canUpdateValues)}"
                            step="0.01"></gl-slider>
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

        const currentOptions = this._flow.options;

        const options = { ...currentOptions, ...formData };

        return await actions.adjustOptions(options);
    }
}
