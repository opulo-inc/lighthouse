/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import { defineButtons } from "../components/buttons";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import type { Check } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class PfPrimaryNozzle extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.name)
    accessor _name!: string;

    @watch(store.leaves.reference_position)
    accessor _referencePosition!: Vec3;

    @watch(store.leaves.initial_offset)
    accessor _initialOffset!: Vec3;

    @watch(store.leaves.initial_position)
    accessor _initialPosition!: Vec3;

    @watch(store.leaves.offset)
    accessor _offset!: Vec3;

    @watch(store.leaves.position)
    accessor _position!: Vec3;

    @watch(isBusy)
    accessor _isBusy!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                action: actions.skip,
                variant: "secondary",
            },
            continue: {
                action: actions.moveToReference,
            },
            confirm: {
                action: actions.confirm,
                title: "Confirm",
                variant: "success",
            },
        },
        {
            busy: () => this._isBusy,
        },
    );

    override render() {
        const { _state, _name, _position, _initialOffset, _offset, _buttons } = this;

        const joggerPart = html`<df-jogger-xyz
            .position=${_position}
            .adjustPosition=${actions.adjustPosition}
            name=${_name}></df-jogger-xyz>`;

        const parts = {
            initial: html`<p>initializing...</p>`,
            started: [
                html`<p>
                    Ready to check the primary nozzle offset. Ensure that the machine is clear and click continue to
                    move the <code>${_name}</code> nozzle to the homing fiducial, or skip to use the current offset.
                </p>`,
                html`<gl-center>
                    <gl-panel title="Primary nozzle">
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
                                <label for="z">Z</label>
                                <gl-text-input
                                    name="z"
                                    readonly
                                    value="${Formatters.mm(_initialOffset[2])}"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>
                </gl-center>`,
                _buttons.skip(),
                _buttons.continue(),
            ],
            moving_to_reference: html`<p>Moving the <code>${_name}</code> nozzle to the homing fiducial...</p>`,
            pending: [
                html`<p>
                    Adjust the <code>${_name}</code> nozzle position until it is exactly over the homing fiducial and
                    click confirm to save the offset and continue.
                </p>`,
                html` <gl-center>
                    ${joggerPart}
                    <gl-panel title="Primary nozzle">
                        <gl-stack>
                            <gl-field label="Name">
                                <gl-text-input readonly value="${_name}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Offset">
                                <label for="x">X</label>
                                <gl-text-input name="x" readonly value="${Formatters.mm(_offset[0])}"></gl-text-input>
                                <label for="y">Y</label>
                                <gl-text-input name="y" readonly value="${Formatters.mm(_offset[1])}"></gl-text-input>
                                <label for="z">Z</label>
                                <gl-text-input
                                    name="z"
                                    readonly
                                    value="${Formatters.mm(_offset[2])}"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Previous offset">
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
                                <label for="z">Z</label>
                                <gl-text-input
                                    name="z"
                                    readonly
                                    value="${Formatters.mm(_initialOffset[2])}"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>
                </gl-center>`,
                _buttons.confirm(),
            ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html`<df-step-layout title="Primary nozzle"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout>`;
    }
}
