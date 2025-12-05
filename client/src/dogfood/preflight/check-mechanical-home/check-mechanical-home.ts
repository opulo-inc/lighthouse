/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import "../../components/host-error";
import { cancelButtonDefinition, makeButtons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";

import type { Result } from "@glimmer/dogfood/common/result";
import type { CheckMechanicalHome } from "./schema";
import { actions, store } from "./store";

@element
export class DfCheckMechanicalHome extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.leaves.state)
    accessor _state!: CheckMechanicalHome["state"];

    @watch(store.leaves.result)
    accessor _result!: Result<null> | null;

    @watch(store.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(store.leaves.busy)
    accessor _isBusy!: boolean;

    private _buttons = makeButtons(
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
            cancel: cancelButtonDefinition(actions.cancel),
        },
        () => this._isBusy,
    );

    protected override render(): unknown {
        const { _buttons, _state, _result, _isOptional } = this;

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
            errored: [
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

        return html`<df-step-layout title="Mechanical home">
            ${_buttons.cancel()} ${_buttons.busyIndicator()} ${parts}
        </df-step-layout>`;
    }
}
