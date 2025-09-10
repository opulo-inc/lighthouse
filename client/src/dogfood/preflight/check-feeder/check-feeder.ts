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
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import { store, type Feeder } from "./store";

@element
export class DfCheckFeeder extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _state = useSelector(
        this,
        store.select(({ pending, state, jogger }) => ({ pending, state, jogger })),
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
        checkPresence: {
            name: "check presence",
            action: "checkPresence",
        },
        moveToPick: {
            name: "continue",
            action: "confirmPresent",
            variant: "success",
        },
        confirm: {
            action: "confirmPosition",
            variant: "success",
        },
    });

    protected override render() {
        const { state, pending, jogger } = this._state.get();
        const buttons = this._buttons.render;

        const name = pending.name;
        const nozzleName = pending.nozzle;

        const joggerPart = html`<df-jogger
            .jogger=${jogger}
            .adjustPosition=${store.get().adjustPosition}
            name="${nozzleName} nozzle"></df-jogger>`;
        const pendingPart = this._renderPending(pending);

        const parts = {
            initial: [
                html`<p>Do you want to check the feed position for <strong>${name}</strong>?</p>`,
                buttons({ skip: true, start: true }),
                pendingPart,
            ],
            checking_presence: [
                html`<p>Checking presence of <strong>${name}</strong>...</p>`,
                buttons({ checkPresence: false, moveToPick: false }),
                pendingPart,
            ],
            not_present: [
                html`<p>Feeder <strong>${name}</strong> is not present, double-check and retry.</p>`,
                buttons({ checkPresence: true, moveToPick: false }),
                pendingPart,
            ],
            present: [
                html`<p>
                    Feeder <strong>${name}</strong> is present, click <strong>continue</strong> to move the
                    ${nozzleName} nozzle to the pick location.
                </p>`,
                buttons({ checkPresence: true, moveToPick: true }),
                pendingPart,
            ],
            pending: [
                html`<p>
                    Adjust the ${nozzleName} nozzle's position until it is over the pick location for feeder
                    <strong>${name}</strong>.
                </p>`,
                buttons({ confirm: true }),
                joggerPart,
                pendingPart,
            ],
            confirmed: nothing,
            skipped: nothing,
        }[state];

        return html` <df-step-layout title="Check feeder"> ${parts} </df-step-layout> `;
    }

    private _renderPending({ name, nozzle, present, position, part }: Feeder) {
        const [x, y, z] = position ?? [0, 0, 0];

        return html`<gl-panel part="pending" title="Feeder" icon="mystery">
            <gl-stack>
                <gl-field label="Name">
                    <gl-text-input readonly value="${name}"></gl-text-input>
                </gl-field>
                <gl-field label="Present">
                    <gl-text-input readonly value="${present ? "yes" : "no"}"></gl-text-input>
                </gl-field>
                <gl-field label="Nozzle">
                    <gl-text-input readonly value="${nozzle}"></gl-text-input>
                </gl-field>
                <gl-field label="Part">
                    <gl-text-input readonly value="${part}"></gl-text-input>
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
