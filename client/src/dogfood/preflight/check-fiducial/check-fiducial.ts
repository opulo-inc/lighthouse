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
import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";

import "../../components/host-error";
import type { JoggerXY } from "../common/jogger";
import { cancelButtonDefinition, makeButtons } from "../components/buttons";
import "../components/camera-preview";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import type { CheckFiducial, MeasureError, MeasureFiducialOptions, XYMeasurementResult } from "./schema";
import { actions, store } from "./store";

@element
export class DfCheckFiducial extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.select(({ check: { name } }) => name))
    accessor _name!: string;

    @watch(store.select(({ check: { board_name } }) => board_name))
    accessor _boardName!: string;

    @watch(store.select(({ check: { board_position } }) => board_position))
    accessor _boardPosition!: Vec2;

    @watch(store.select(({ check: { state } }) => state))
    accessor _state!: CheckFiducial["state"];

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
        const { _state, _isOptional, _result, _jogger, _options, _buttons, _boardName: _board_name, _name } = this;

        const sidebarParts = [
            this._renderInfo(),
            this._renderDetectionOptions(_options),
            html`<df-jogger-xy
                slot="sidebar"
                .jogger=${_jogger}
                .adjustPosition=${actions.adjustPosition}
                name="head"></df-jogger-xy>`,
        ];

        const fullnamePart = html`<code>${_board_name} : ${_name}</code>`;

        const cameraPart = this._renderCamera(_state == "measured" || _state == "failed", _result?.error);

        const parts = {
            initial: html`<p>Initializing...</p>`,
            prepared: _isOptional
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
            moving_to_start: html`<p>Moving to rough fiducial position...</p>`,
            moved_to_start: html`<p>Moved to rough position, starting measurement...</p>`,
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

    private _renderCamera(showVision: boolean, error?: MeasureError | null) {
        return html`<df-camera-preview slot="camera" show-top show-vision selected=${showVision ? "vision" : "top"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderInfo() {
        const {
            _state,
            _name,
            _boardName,
            _boardPosition: [bx, by],
            _initialPosition,
            _position,
        } = this;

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

        const options = { ...this._options, ...formData };

        return await this._busyKeeper.track(actions.adjustOptions(options));
    }
}
