/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import "../../components/host-error";
import { cancelButtonDefinition, makeButtons } from "../components/buttons";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import type { JoggerXYZ } from "../common/jogger";
import type { CheckFeeder } from "./schema";
import { actions, store } from "./store";

@element
export class DfCheckFeeder extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(store.select(({ check: { state } }) => state))
    accessor _state!: CheckFeeder["state"];

    @watch(store.select(({ check: { name } }) => name))
    accessor _name!: string;

    @watch(store.select(({ check: { part } }) => part))
    accessor _part!: string;

    @watch(store.select(({ check: { nozzle } }) => nozzle))
    accessor _nozzle!: string;

    @watch(store.select(({ check: { pick_position } }) => pick_position))
    accessor _pickPosition!: string;

    @watch(store.select(({ check: { feed_distance_mm } }) => feed_distance_mm))
    accessor _feedDistanceMM!: string;

    @watch(store.select(({ check: { rotation_in_tape } }) => rotation_in_tape))
    accessor _rotationInTape!: string;

    @watch(store.select(({ check: { photon_address } }) => photon_address))
    accessor _photonAddress!: string | null;

    @watch(store.leaves.jogger)
    accessor _jogger!: JoggerXYZ;

    @watch(store.leaves.busy)
    accessor _isBusy!: boolean;

    private _buttons = makeButtons(
        {
            skip: {
                action: actions.skip,
                variant: "secondary",
            },
            continueToCheckPresence: {
                title: "Continue",
                action: actions.checkPresence,
            },
            retryCheckPresence: {
                title: "Retry",
                action: actions.checkPresence,
            },
            recheckPresence: {
                title: "Recheck",
                action: actions.checkPresence,
            },
            continueToCheckPickPosition: {
                title: "Continue",
                variant: "success",
                action: actions.checkPickPosition,
            },
            confirmPickPosition: {
                action: actions.confirmPickPosition,
                title: "Confirm",
                variant: "success",
            },
            cancel: cancelButtonDefinition(actions.cancel),
        },
        () => this._isBusy,
    );

    protected override render() {
        const { _state, _buttons, _name, _jogger, _nozzle } = this;

        const joggerPart = html`<df-jogger-xyz
            .jogger=${_jogger}
            .adjustPosition=${actions.adjustPickPosition}
            name="${_nozzle} nozzle"></df-jogger-xyz>`;

        const feederPart = this._renderFeeder();
        const namePart = html`<strong>${_name}</strong>`;
        const nozzlePart = html`<em>${_nozzle}</em>`;
        const photonAddressPart = html`<code>${this._photonAddress}</code>`;

        const parts = {
            initial: [
                html`<p>
                    Feeder ${namePart} hasn't been checked for presence, make sure it's on slot ${photonAddressPart} and
                    continue to check presence.
                </p>`,
                feederPart,
                _buttons.continueToCheckPresence(),
            ],
            ready: [
                html`<p>Feeder ${namePart} is ready to go, would you like to re-check it or skip?</p>`,
                feederPart,
                _buttons.recheckPresence(),
                _buttons.skip(),
            ],
            checking_presence: html`<p>Checking presence of ${namePart} at ${photonAddressPart}...</p>`,
            not_present: [
                html`<p>Feeder ${namePart} is not present on slot ${photonAddressPart}, double-check and retry.</p>`,
                feederPart,
                _buttons.retryCheckPresence(),
            ],
            present: [
                html`<p>
                    Feeder ${namePart} found at ${photonAddressPart}, when you're ready, continue to move the
                    ${nozzlePart} nozzle to check the pick position.
                </p>`,
                feederPart,
                _buttons.recheckPresence(),
                _buttons.continueToCheckPickPosition(),
            ],
            moving_to_pick_position: html`<p>Moving the ${nozzlePart} nozzle to ${namePart} pick position...</p>`,
            checking_pick_position: [
                html`<p>
                    Adjust the ${nozzlePart} nozzle's position until it is over the pick position for ${namePart}, then
                    click confirm to finish.
                </p>`,
                joggerPart,
                feederPart,
                _buttons.confirmPickPosition(),
            ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html`
            <df-step-layout title="Check feeder">
                ${_buttons.cancel()} ${_buttons.busyIndicator()} ${parts}
            </df-step-layout>
        `;
    }

    private _renderFeeder() {
        const { _name, _nozzle, _part, _pickPosition, _photonAddress, _feedDistanceMM, _rotationInTape } = this;

        const [x, y, z] = _pickPosition ?? [0, 0, 0];

        return html`<gl-panel part="pending" title="Feeder" icon="mystery">
            <gl-stack>
                <gl-field label="Name">
                    <gl-text-input readonly value="${_name}"></gl-text-input>
                </gl-field>
                <gl-field label="Slot">
                    <gl-text-input readonly value="${_photonAddress ?? "unset"}"></gl-text-input>
                </gl-field>
                <gl-field label="Nozzle">
                    <gl-text-input readonly value="${_nozzle}"></gl-text-input>
                </gl-field>
                <gl-field label="Part">
                    <gl-text-input readonly value="${_part}"></gl-text-input>
                </gl-field>
                <gl-field label="Feed distance">
                    <gl-text-input readonly value="${Formatters.mm(_feedDistanceMM, 2)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Part rotation in tape">
                    <gl-text-input
                        readonly
                        value="${Formatters.degrees(_rotationInTape, 2)}"
                        suffix="°"></gl-text-input>
                </gl-field>
                <gl-field label="Pick position">
                    <label for="x">X</label>
                    <gl-text-input name="x" readonly value="${Formatters.mm(x)}"></gl-text-input>
                    <label for="y">Y</label>
                    <gl-text-input name="y" readonly value="${Formatters.mm(y)}"></gl-text-input>
                    <label for="z">Z</label>
                    <gl-text-input name="z" readonly value="${Formatters.mm(z)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }
}
