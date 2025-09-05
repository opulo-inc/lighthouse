/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";

import "../../components/host-error";
import { Buttons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";

import { store } from "./store";

@element
export class DfCheckMechanicalHome extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _state = useSelector(
        this,
        store.select(({ state, result }) => ({ state, result })),
    );

    private _buttons = new Buttons(this, store, {
        skip: {
            action: "skip",
            variant: "secondary",
        },
        prepare: {
            action: "prepare",
            name: "continue",
        },
        home: {
            action: "home",
            name: "continue",
        },
        retry: {
            action: "prepare",
        },
        confirm: {
            action: "confirm",
            variant: "success",
        },
    });

    protected override render(): unknown {
        const buttons = this._buttons.render;
        const { state, result } = this._state.get();

        const parts = {
            initial: [
                html`<p>The machine has already been mechanically homed, would you like to re-do it?</p>`,
                buttons({ skip: true, prepare: true }),
            ],
            prepared: [
                html`<p>
                    Stepper drivers have been turned off. Make sure the machine nozzles are level and that there is no
                    obstructions and click <strong>continue</strong> to start the homing procedure.
                </p>`,
                buttons({ home: true }),
            ],
            homing: [html`<p>Homing...</p>`, buttons({ retry: false, confirm: false })],
            homed: [
                html`<p>
                    Homing complete, check that the head has succesfully moved to the front-left of the machine and that
                    the nozzles are level.
                </p>`,
                buttons({ retry: true, confirm: true }),
            ],
            errored: [
                html`<p>Homing failed. Check the machine connection and check the machine for mechanical issues.</p>
                    <p>
                        <gl-host-error .error=${result?.error}></gl-host-error>
                    </p>`,
                buttons({ retry: true }),
            ],
            confirmed: nothing,
            skipped: nothing,
        }[state];

        return html`<df-step-layout title="Mechanical home"> ${parts} </df-step-layout>`;
    }
}
