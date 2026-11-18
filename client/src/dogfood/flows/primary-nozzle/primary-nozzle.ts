/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import "@glimmer/dogfood/wizards/components/jogger";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import { actions, type Flow, isBusy, store } from "./store";

@element
export class PfPrimaryNozzle extends GlimmerElement {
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
                action: actions.moveToReference,
            },
            confirm: {
                action: actions.confirm,
                label: "Confirm",
                variant: "success",
            },
        },
        {
            busy: () => isBusy.get(),
        },
    );

    override render() {
        const {
            _flow: { state, name, position, initial_offset, offset },
            _buttons,
        } = this;

        const joggerPart = html`<df-jogger-xyz
            .position=${position}
            .adjustPosition=${actions.adjustPosition}
            name=${name}></df-jogger-xyz>`;

        const parts = {
            initial: html`<p>initializing...</p>`,
            started: [
                html`<p>
                    Ready to check the primary nozzle offset & workplane Z. Ensure that the machine is clear and click
                    continue to move the <code>${name}</code> nozzle to the homing fiducial, or skip to use the current
                    offset.
                </p>`,
                html`<gl-center>
                    <gl-panel label="Primary nozzle">
                        <gl-stack>
                            <gl-field label="Name">
                                <gl-text-input readonly value="${name}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Offset">
                                <label for="x">X</label>
                                <gl-text-input
                                    name="x"
                                    readonly
                                    value="${Formatters.mm(initial_offset[0])}"></gl-text-input>
                                <label for="y">Y</label>
                                <gl-text-input
                                    name="y"
                                    readonly
                                    value="${Formatters.mm(initial_offset[1])}"></gl-text-input>
                                <label for="z">Z</label>
                                <gl-text-input
                                    name="z"
                                    readonly
                                    value="${Formatters.mm(initial_offset[2])}"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>
                </gl-center>`,
                _buttons.skip(),
                _buttons.continue(),
            ],
            moving_to_reference: html`<p>Moving the <code>${name}</code> nozzle to the homing fiducial...</p>`,
            pending: [
                html`<p>
                        Adjust the <code>${name}</code> nozzle position until it is exactly over the homing fiducial and
                        click confirm to save the offset and workplane Z.
                    </p>
                    <p>
                        Note that the initial movement placed the nozzle 5mm above the workplane as a safety precaution.
                        Ensure the nozzle tip is touching the homing fiducial before confirming.
                    </p>`,
                html` <gl-center>
                    ${joggerPart}
                    <gl-panel label="Primary nozzle">
                        <gl-stack>
                            <gl-field label="Name">
                                <gl-text-input readonly value="${name}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Offset">
                                <label for="x">X</label>
                                <gl-text-input name="x" readonly value="${Formatters.mm(offset[0])}"></gl-text-input>
                                <label for="y">Y</label>
                                <gl-text-input name="y" readonly value="${Formatters.mm(offset[1])}"></gl-text-input>
                                <label for="z">Z</label>
                                <gl-text-input
                                    name="z"
                                    readonly
                                    value="${Formatters.mm(offset[2])}"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Previous offset">
                                <label for="x">X</label>
                                <gl-text-input
                                    name="x"
                                    readonly
                                    value="${Formatters.mm(initial_offset[0])}"></gl-text-input>
                                <label for="y">Y</label>
                                <gl-text-input
                                    name="y"
                                    readonly
                                    value="${Formatters.mm(initial_offset[1])}"></gl-text-input>
                                <label for="z">Z</label>
                                <gl-text-input
                                    name="z"
                                    readonly
                                    value="${Formatters.mm(initial_offset[2])}"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>
                </gl-center>`,
                _buttons.confirm(),
            ],
            done: html`<p>Done!</p>`,
        }[state];

        return html`<df-step-layout label="Primary nozzle"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout>`;
    }
}
