/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/components/host-error";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import "@glimmer/dogfood/wizards/components/jogger";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import type { FeederCheck, Vec3 } from "./schema";
import { feederActions, feederStore, isFeederBusy } from "./store";

@element
export class PfFeeder extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    @watch(feederStore.leaves.state)
    accessor _state!: FeederCheck["state"];

    @watch(feederStore.leaves.name)
    accessor _name!: string;

    @watch(feederStore.leaves.part)
    accessor _part!: string;

    @watch(feederStore.leaves.nozzle)
    accessor _nozzle!: string;

    @watch(feederStore.leaves.pick_position)
    accessor _pickPosition!: Vec3;

    @watch(feederStore.leaves.feed_distance_mm)
    accessor _feedDistanceMM!: number;

    @watch(feederStore.leaves.rotation_in_tape)
    accessor _rotationInTape!: number;

    @watch(feederStore.leaves.photon_address)
    accessor _photonAddress!: string | null;

    @watch(isFeederBusy)
    accessor _isBusy!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                action: feederActions.skip,
                variant: "accent",
            },
            continueToCheckPresence: {
                label: "Continue",
                action: feederActions.checkPresence,
            },
            retryCheckPresence: {
                label: "Retry",
                action: feederActions.checkPresence,
            },
            recheckPresence: {
                label: "Recheck",
                action: feederActions.checkPresence,
            },
            continueToCheckPickPosition: {
                label: "Continue",
                variant: "success",
                action: feederActions.checkPickPosition,
            },
            confirmPickPosition: {
                action: feederActions.confirmPickPosition,
                label: "Confirm",
                variant: "success",
            },
        },
        {
            busy: () => this._isBusy,
        },
    );

    protected override render() {
        const { _state, _name, _pickPosition, _nozzle, _buttons } = this;

        const joggerPart = html` <df-jogger-xyz
            .position=${_pickPosition}
            .adjustPosition=${feederActions.adjustPickPosition}
            name="${_nozzle} nozzle"></df-jogger-xyz>`;

        const feederPart = this._renderFeeder();
        const namePart = html`<strong>${_name}</strong>`;
        const nozzlePart = html`<em>${_nozzle}</em>`;
        const photonAddressPart = html`<code>${this._photonAddress}</code>`;

        const parts = {
            initial: [
                html`<p>
                        Feeder ${namePart} hasn't been checked for presence, make sure it's on slot ${photonAddressPart}
                        and continue to check presence.
                    </p>
                    <gl-center>${feederPart}</gl-center> `,
                _buttons.continueToCheckPresence(),
            ],
            ready: [
                html`<p>Feeder ${namePart} is ready to go, would you like to re-check it or skip?</p>
                    <gl-center>${feederPart}</gl-center>`,
                _buttons.skip(),
                _buttons.recheckPresence(),
            ],
            checking_presence: html`<p>Checking presence of ${namePart} at ${photonAddressPart}...</p>`,
            not_present: [
                html`<p>Feeder ${namePart} is not present on slot ${photonAddressPart}, double-check and retry.</p>
                    <gl-center>${feederPart}</gl-center>`,
                _buttons.retryCheckPresence(),
            ],
            present: [
                html`<p>
                        Feeder ${namePart} found at ${photonAddressPart}, when you're ready, continue to move the
                        ${nozzlePart} nozzle to check the pick position.
                    </p>
                    <gl-center>${feederPart}</gl-center>`,
                _buttons.recheckPresence(),
                _buttons.continueToCheckPickPosition(),
            ],
            moving_to_pick_position: html`<p>Moving the ${nozzlePart} nozzle to ${namePart} pick position...</p>`,
            checking_pick_position: [
                html`<p>
                        Adjust the ${nozzlePart} nozzle's position until it is over the pick position for ${namePart},
                        then click confirm to finish.
                    </p>
                    <gl-center>${joggerPart}${feederPart}</gl-center> `,
                _buttons.confirmPickPosition(),
            ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html`<df-step-layout label="Check feeder"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout> `;
    }

    private _renderFeeder() {
        const { _name, _nozzle, _part, _pickPosition, _photonAddress, _feedDistanceMM, _rotationInTape } = this;

        const [x, y, z] = _pickPosition ?? [0, 0, 0];

        return html`<gl-panel part="pending" label="Feeder" icon="mystery">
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
