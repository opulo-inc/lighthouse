/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { dotProperty, element, html } from "@glimmer/lit";

import "../../components/host-error";
import { defineButtons } from "../../preflight/components/buttons";
import { baseStepStyles } from "../../preflight/components/step-layout";

import { useSelector, useStore } from "@glimmer/common/yrsa";
import { type Store } from "./store";

@element
export class PfMechanicalHome extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @dotProperty()
    store!: Store;

    private _buttons = defineButtons(
        {
            skip: {
                action: async () => await this.store.actions.skip(),
                variant: "accent",
            },
            prepare: {
                label: "continue",
                action: async () => await this.store.actions.prepare(),
            },
            home: {
                label: "continue",
                action: async () => await this.store.actions.home(),
            },
            retry: {
                action: async () => await this.store.actions.prepare(),
            },
            confirm: {
                action: async () => await this.store.actions.confirm(),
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

    protected override render(): unknown {
        const { store, _buttons } = this;
        const { state, result, is_optional } = store.store.get();

        const parts = {
            initial: html`<p>initializing...</p>`,
            preparing: html`<p>Turning off steppers...</p>`,
            prepared: [
                html`<p>
                    Stepper drivers have been turned off. Make sure the machine nozzles are level and that there are no
                    obstructions and click <strong>continue</strong> to start the homing procedure.
                </p>`,
                _buttons.home(),
            ],
            homing: html`<p>Homing...</p>`,
            failed: [
                html`<p>Homing failed. Check the machine connection and check the machine for mechanical issues.</p>
                    <p>
                        <gl-host-error .error=${result?.error}></gl-host-error>
                    </p>`,
                _buttons.retry(),
            ],
            homed: is_optional
                ? [
                      html`<p>The machine has already been homed. Would you like to perform this again or skip?</p>`,
                      _buttons.skip(),
                      _buttons.prepare(),
                  ]
                : [
                      html`<p>
                          Homing complete, check that the head has succesfully moved to the front-left of the machine
                          and that the nozzles are level.
                      </p>`,
                      _buttons.retry(),
                      _buttons.confirm(),
                  ],
            done: html`<p>Done!</p>`,
        }[state];

        return html`<df-step-layout label="Mechanical home"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout>`;
    }
}
