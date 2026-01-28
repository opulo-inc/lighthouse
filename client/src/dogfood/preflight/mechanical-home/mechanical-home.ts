/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import type { Result } from "@glimmer/dogfood/common/result";
import { hostStore } from "@glimmer/dogfood/stores";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import "../../components/host-error";
import { defineButtons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";

import type { Check } from "./schema";
import { actions, store } from "./store";

@element
export class PfMechanicalHome extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.result)
    accessor _result!: Result<null> | null;

    @watch(store.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(hostStore.leaves.busy)
    accessor _hostBusy!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                action: actions.skip,
                variant: "success",
            },
            prepare: {
                title: "continue",
                action: actions.prepare,
            },
            home: {
                title: "continue",
                action: actions.home,
            },
            retry: {
                action: actions.prepare,
            },
            redo: {
                action: actions.prepare,
                variant: "accent",
            },
            confirm: {
                action: actions.confirm,
                variant: "success",
            },
        },
        {
            busy: () => this._hostBusy,
        },
    );

    protected override render(): unknown {
        const { _state, _result, _isOptional, _buttons } = this;

        const parts = {
            initial: html`<p>initializing...</p>`,
            preparing: html`<p>Turning off steppers...</p>`,
            prepared: [
                html`<p>
                    Stepper drivers have been turned off. Make sure the machine nozzles are level and that there is no
                    obstructions and click <strong>continue</strong> to start the homing procedure.
                </p>`,
                _buttons.home(),
            ],
            homing: html`<p>Homing...</p>`,
            failed: [
                html`<p>Homing failed. Check the machine connection and check the machine for mechanical issues.</p>
                    <p>
                        <gl-host-error .error=${_result?.error}></gl-host-error>
                    </p>`,
                _buttons.retry(),
            ],
            homed: _isOptional
                ? [
                      html`<p>The machine has already been homed. Would you like to perform this again or skip?</p>`,
                      _buttons.redo(),
                      _buttons.skip(),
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

        return html`<df-step-layout title="Mechanical home"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout>`;
    }
}
