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

import { emptyMeasureFiducialOptions, type MeasureFiducialOptions, type PendingFiducial } from "../common/fiducials";
import type { MeasureError } from "../common/measurement";
import { store, type CheckBoardFiducialState } from "./store";

@element
export class DfCheckBoardFiducial extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _store = useSelector(
        this,
        store.select(({ state, pending, result, board, jogger, lastActionWasMeasure }) => ({
            state,
            pending,
            result,
            board,
            jogger,
            lastActionWasMeasure,
        })),
    );

    private _buttons = new Buttons(this, store, {
        manual: {
            action: "confirm",
            variant: "danger",
        },
        measure: {
            action: "measure",
            variant: "secondary",
        },
        confirm: {
            action: "confirm",
            variant: "success",
        },
    });

    protected override render(): unknown {
        const { state, result, pending, board, jogger, lastActionWasMeasure } = this._store.get();
        const buttons = this._buttons.render;

        const sidebarParts = [
            this._renderPending(state, pending),
            html`<df-jogger-xy
                slot="sidebar"
                .jogger=${jogger}
                .adjustPosition=${store.get().adjustPosition}
                name="head"></df-jogger-xy>`,
            this._renderDetectionOptions(pending.options),
        ];
        const cameraPart = this._renderCamera(lastActionWasMeasure, result?.error);

        const boardName = board.name;
        const fiducialName = pending.initial.name;

        const parts = {
            initial: nothing,
            preparing: [
                html`<p>Moving to <strong>${boardName} : ${fiducialName}</strong>...</p>`,
                buttons({ manual: false, measure: false, confirm: false }),
                cameraPart,
                ...sidebarParts,
            ],
            pending: [
                html`<p>
                    Check the position of <strong>${boardName} : ${fiducialName}</strong> and either retry measurement
                    or manually set the position.
                </p>`,
                buttons({ manual: true, measure: true, confirm: false }),
                cameraPart,
                ...sidebarParts,
            ],
            measuring: [
                html`<p>Measuring <strong>${boardName} : ${fiducialName}</strong>...</p>`,
                buttons({ manual: false, measure: false, confirm: false }),
                cameraPart,
                ...sidebarParts,
            ],
            measured: [
                html`<p>
                    Check the position of <strong>${boardName} : ${fiducialName}</strong> and either retry measurement
                    or manually adjust the position.
                </p>`,
                buttons({ manual: false, measure: true, confirm: true }),
                cameraPart,
                ...sidebarParts,
            ],
            confirmed: nothing,
        }[state];

        return html` <df-step-layout title="Check fiducial"> ${parts} </df-step-layout> `;
    }

    private _renderCamera(lastActionWasMeasure: boolean, error?: MeasureError | null) {
        return html`<df-camera-preview
            slot="camera"
            show-top
            show-vision
            selected=${lastActionWasMeasure ? "vision" : "top"}>
            ${error
                ? html`<gl-host-error slot="message" title=${error.message} .error=${error.error}></gl-host-error>`
                : nothing}
        </df-camera-preview>`;
    }

    private _renderPending(state: CheckBoardFiducialState, { position: [x, y] }: PendingFiducial) {
        const isDetected = state == "measured";

        return html`<gl-panel slot="sidebar" title="Fiducial" icon="${isDetected ? "mystery" : "edit"}">
            <gl-stack>
                <gl-field label="X">
                    <gl-text-input readonly value="${x.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Y">
                    <gl-text-input readonly value="${y.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }

    private _renderDetectionOptions({ light_sensitivity, diameter }: MeasureFiducialOptions) {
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
                            step="0.001"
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
        const options = { ...emptyMeasureFiducialOptions(), ...formData };

        await store.get().adjustOptions(options);
    }
}
