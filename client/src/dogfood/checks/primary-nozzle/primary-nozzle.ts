/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, useStore } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { GlimmerElement } from "@glimmer/elements";
import { dotProperty, element, html } from "@glimmer/lit";

import { defineButtons } from "../../preflight/components/buttons";
import "../../preflight/components/jogger";
import { baseStepStyles } from "../../preflight/components/step-layout";

import { type Store } from "./store";

@element
export class PfPrimaryNozzle extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @dotProperty()
    store!: Store;

    private _buttons = defineButtons(
        {
            skip: {
                action: async () => this.store.actions.skip(),
                variant: "accent",
            },
            continue: {
                action: async () => this.store.actions.moveToReference(),
            },
            confirm: {
                action: async () => this.store.actions.confirm(),
                label: "Confirm",
                variant: "success",
            },
        },
        {
            busy: () => this.store.isBusy.get(),
        },
    );

    override connectedCallback(): void {
        super.connectedCallback();
        useStore(this, this.store.store);
        useSelector(this, this.store.isBusy);
    }

    override render() {
        const { store, _buttons } = this;
        const { actions } = store;
        const { state, name, position, initial_offset, offset } = store.store.get();

        const joggerPart = html`<df-jogger-xyz
            .position=${position}
            .adjustPosition=${actions.adjustPosition}
            name=${name}></df-jogger-xyz>`;

        const parts = {
            initial: html`<p>initializing...</p>`,
            started: [
                html`<p>
                    Ready to check the primary nozzle offset. Ensure that the machine is clear and click continue to
                    move the <code>${name}</code> nozzle to the homing fiducial, or skip to use the current offset.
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
                    click confirm to save the offset and continue.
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
