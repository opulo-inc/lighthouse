/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import "@glimmer/dogfood/components/host-error";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import type { CapturedException, Result, State, StepOutcome } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class PfMechanicalHome extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.leaves.state)
    accessor _state!: State;

    @watch(store.leaves.outcome)
    accessor _outcome!: StepOutcome;

    @watch(store.leaves.home_result)
    accessor _home_result!: Result<null, CapturedException> | null;

    @watch(store.leaves.is_optional)
    accessor _is_optional!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                action: actions.skip,
                variant: "accent",
            },
            prepare: {
                label: "continue",
                action: actions.prepare,
            },
            home: {
                label: "continue",
                action: actions.home,
            },
            retry: {
                action: actions.prepare,
            },
            confirm: {
                action: actions.confirm,
                variant: "success",
            },
        },
        {
            busy: () => isBusy.get(),
        },
    );

    @watch(isBusy)
    accessor _isBusy!: boolean;

    protected override render(): unknown {
        const { _buttons, _state, _home_result, _is_optional } = this;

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
                        <gl-host-error .error=${_home_result?.error}></gl-host-error>
                    </p>`,
                _buttons.retry(),
            ],
            homed: _is_optional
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
        }[_state];

        return html`<df-step-layout label="Mechanical home"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout>`;
    }
}
