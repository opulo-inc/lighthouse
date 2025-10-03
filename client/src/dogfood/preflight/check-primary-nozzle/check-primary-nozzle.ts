/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import { Buttons } from "../components/buttons";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import { store, type PendingNozzleXYZ } from "./store";

@element
export class DfCheckPrimaryNozzle extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _state = useSelector(
        this,
        store.select(({ state, pending, name, jogger }) => ({ state, pending, name, jogger })),
    );

    private _buttons = new Buttons(this, store, {
        skip: {
            action: "skip",
            variant: "secondary",
        },
        start: {
            name: "continue",
            action: "start",
        },
        confirm: {
            action: "confirm",
            variant: "success",
        },
    });

    override render() {
        const { state, pending, name, jogger } = this._state.get();
        const buttons = this._buttons.render;

        const pendingPart = this._renderPending(pending);
        const joggerPart = html`<df-jogger-xyz
            .jogger=${jogger}
            .adjustPosition=${store.get().adjustPosition}
            name="${name} nozzle"></df-jogger-xyz>`;

        const parts = {
            initial: [
                html`<p>The primary nozzle offset has already been calibrated, would you like to re-calibrate?</p>`,
                buttons({ skip: true, start: true }),
                pendingPart,
            ],
            preparing: [
                html`<p>Moving primary nozzle to homing fiducial...</p>`,
                buttons({ skip: false, start: false }),
                pendingPart,
            ],
            pending: [
                html`<p>
                    Jog the primary nozzle over the homing fiducial and click <strong>confirm</strong> to capture the
                    nozzle offset.
                </p>`,
                buttons({ confirm: true }),
                joggerPart,
            ],
            confirmed: {},
            skipped: {},
        }[state];

        return html`<df-step-layout title="Primary nozzle"> ${parts} </df-step-layout>`;
    }

    private _renderPending({ initial: { name }, position: [x, y, z] }: PendingNozzleXYZ) {
        return html`<gl-panel part="pending" title="Nozzle offset" icon="mystery">
            <gl-stack>
                <gl-field label="Name">
                    <gl-text-input readonly value="${name}"></gl-text-input>
                </gl-field>
                <gl-field label="X">
                    <gl-text-input readonly value="${x.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Y">
                    <gl-text-input readonly value="${y.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Z">
                    <gl-text-input readonly value="${z.toFixed(3)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }
}
