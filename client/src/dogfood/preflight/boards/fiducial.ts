/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import "@glimmer/dogfood/components/cameras";
import "@glimmer/dogfood/components/host-error";
import { hostStore } from "@glimmer/dogfood/stores";
import { GlimmerElement } from "@glimmer/elements";
import { element, hold, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import type { FiducialOptions, XYResult } from "../common/measurement";
import { defineButtons } from "../components/buttons";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import type { FiducialCheck } from "./schema";
import { fiducialActions, fiducialPromises, fiducialStore } from "./store";

@element
export class PfFiducial extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(fiducialStore.leaves.name)
    accessor _name!: string;

    @watch(fiducialStore.leaves.board_name)
    accessor _boardName!: string;

    @watch(fiducialStore.leaves.board_position)
    accessor _boardPosition!: Vec2;

    @watch(fiducialStore.leaves.state)
    accessor _state!: FiducialCheck["state"];

    @watch(fiducialStore.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(fiducialStore.leaves.result)
    accessor _result!: XYResult | null;

    @watch(fiducialStore.leaves.initial_position)
    accessor _initialPosition!: Vec2 | null;

    @watch(fiducialStore.leaves.position)
    accessor _position!: Vec2 | null;

    @watch(fiducialStore.leaves.options)
    accessor _options!: FiducialOptions;

    @watch(hostStore.leaves.busy)
    accessor _hostBusy!: boolean;

    @watch(fiducialPromises.leaves.busy)
    accessor _promisesBusy!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                action: fiducialActions.skip,
                variant: "secondary",
            },
            redo: {
                action: fiducialActions.measure,
                variant: "accent",
            },
            continue: {
                action: fiducialActions.measure,
            },
            retry: {
                action: fiducialActions.measure,
            },
            confirmManual: {
                action: fiducialActions.confirmManual,
                title: "Manual",
                variant: "danger",
            },
            confirmMeasured: {
                action: fiducialActions.confirmMeasured,
                title: "Confirm",
                variant: "success",
            },
        },
        {
            busy: () => this._hostBusy,
        },
    );

    protected override render(): unknown {
        const { _state, _isOptional, _position, _options, _boardName: _board_name, _name, _buttons } = this;

        const sidebarParts = [
            this._renderInfo(),
            this._renderDetectionOptions(_options),
            html`<df-jogger-xy
                slot="sidebar"
                .position=${_position}
                .adjustPosition=${fiducialActions.adjustPosition}
                name="head"></df-jogger-xy>`,
        ];

        const fullnamePart = html`<code>${_board_name} : ${_name}</code>`;

        const cameraPart = this._renderCamera();

        const parts = {
            initial: html`<p>Initializing...</p>`,
            started: _isOptional
                ? [
                      html`<p>
                          Fiducial ${fullnamePart} has already been located, would you like to re-check or skip?
                      </p>`,
                      _buttons.redo(),
                      _buttons.skip(),
                  ]
                : [
                      html`<p>
                          Ready to locate fiducial ${fullnamePart}, ensure machine is clear and click continue to start
                          measuring.
                      </p>`,
                      _buttons.continue(),
                  ],
            moving_to_initial: html`<p>Moving to rough fiducial position...</p>`,
            moved_to_initial: html`<p>Moved to rough position, starting measurement...</p>`,
            measuring: html`<p>Measuring...</p>`,
            measured: [
                html`<p>
                    Measured fiducial ${fullnamePart}, double check that the fiducial is centered and adjust or confirm
                    to continue.
                </p>`,
                _buttons.retry(),
                _buttons.confirmMeasured(),
                cameraPart,
                ...sidebarParts,
            ],
            failed: [
                html`<p>
                    Failed to measure fiducial ${fullnamePart}, adjust position and options and retry measurement or
                    manually align the fiducial to continue.
                </p>`,
                _buttons.confirmManual(),
                _buttons.retry(),
                cameraPart,
                ...sidebarParts,
            ],
            modified: [
                html`<p>
                    Locating ${fullnamePart}. Adjust position and options and either retry measurement or confirm the
                    position manually to continue.
                </p>`,
                _buttons.confirmManual(),
                _buttons.retry(),
                cameraPart,
                ...sidebarParts,
            ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html`<df-step-layout title="Check fiducial">
            ${_buttons.cancel()} ${_buttons.busyIndicator()} ${parts}
        </df-step-layout> `;
    }

    private _renderCamera() {
        const { _state, _result } = this;

        const showVision = _state == "measured" || _state == "failed";

        return html`<df-cameras
            slot="camera"
            show-top
            show-vision
            .visionResult=${_result}
            selected=${showVision ? "vision" : "top"}>
        </df-cameras>`;
    }

    private _renderInfo() {
        const {
            _state,
            _name,
            _boardName,
            _boardPosition: [bx, by],
            _initialPosition,
            _position,
            _result,
        } = this;

        const errorPart = _result?.error
            ? html`<gl-host-error title=${_result.error.message} .error=${_result.error.error}></gl-host-error>`
            : nothing;

        const [ix, iy] = _initialPosition ?? [0, 0];
        const [x, y] = _position ?? [0, 0];

        return html`<gl-panel slot="sidebar" title="Fiducial" icon="${_state == "measured" ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="Board">
                    <gl-text-input name="board_name" readonly value="${_boardName}"></gl-text-input>
                </gl-field>
                <gl-field label="Fiducial">
                    <gl-text-input name="board_name" readonly value="${_name}"></gl-text-input>
                </gl-field>
                <gl-field label="Board position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(bx)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(by)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Initial position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(ix)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(iy)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Measured position">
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

        return await fiducialActions.adjustOptions(options);
    }
}
