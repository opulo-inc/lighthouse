/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";

import "../../components/host-error";
import { Buttons } from "../components/buttons";
import "../components/jogger";
import { baseStepStyles } from "../components/step-layout";

import Formatters from "@glimmer/dogfood/common/formatters";
import type { CheckFeeder } from "./schema";
import { store } from "./store";

@element
export class DfCheckFeeder extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _feeder = useSelector(
        this,
        store.select(({ feeder }) => feeder),
    );
    private _jogger = useSelector(
        this,
        store.select(({ jogger }) => jogger),
    );

    private _buttons = new Buttons(this, store, {
        skip: {
            action: "skip",
            variant: "secondary",
        },
        recheck: {
            name: "check",
            action: "checkPresence",
        },
        checkPresence: {
            name: "check presence",
            action: "checkPresence",
        },
        checkPickXYZ: {
            name: "Check XYZ",
            action: "checkPickXYZ",
            variant: "success",
        },
        confirmPickXYZ: {
            name: "Confirm",
            action: "confirmPickXYZ",
            variant: "success",
        },
    });

    protected override render() {
        const feeder = this._feeder.get();
        const jogger = this._jogger.get();

        const buttons = this._buttons.render;

        const { name, nozzle, photon_address } = feeder;

        const joggerPart = html`<df-jogger-xyz
            .jogger=${jogger}
            .adjustPosition=${store.get().adjustPickXYZ}
            name="${nozzle} nozzle"></df-jogger-xyz>`;

        const feederPart = this._renderFeeder(feeder);
        const namePart = html`<strong>${name}</strong>`;
        const nozzlePart = html`<em>${nozzle}</em>`;
        const photonAddressPart = html`<code>${photon_address}</code>`;

        const parts = {
            ready: [
                html`<p>Feeder ${namePart} is ready to go, would you like to re-check it or skip?</p>`,
                buttons({ skip: true, recheck: true }),
                feederPart,
            ],
            presence_unknown: [
                html`<p>
                    Feeder ${namePart} hasn't been checked for presence, make sure it's on slot ${photonAddressPart} and
                    continue to check presence.
                </p>`,
                buttons({ checkPresence: true }),
                feederPart,
            ],
            checking_presence: [
                html`<p>Checking presence of ${namePart} at ${photonAddressPart}...</p>`,
                buttons({ checkPresence: false }),
                feederPart,
            ],
            not_present: [
                html`<p>Feeder ${namePart} is not present on slot ${photonAddressPart}, double-check and retry.</p>`,
                buttons({ checkPresence: true }),
                feederPart,
            ],
            present: [
                html`<p>
                    Feeder ${name} found at ${photonAddressPart}, when you're ready, continue to move the ${nozzlePart}
                    to check the pick position.
                </p>`,
                buttons({ checkPresence: true, checkPickXYZ: true }),
                feederPart,
            ],
            moving_to_pick_xyz: [
                html`<p>Moving ${nozzlePart} nozzle to ${namePart} pick position...</p>`,
                buttons(),
                feederPart,
            ],
            checking_pick_xyz: [
                html`<p>
                    Adjust the ${nozzlePart} nozzle's position until it is over the pick position for ${namePart}, then
                    confirm to finish.
                </p>`,
                buttons({ confirmPickXYZ: true }),
                joggerPart,
                feederPart,
            ],
            done: html`<p>Done! Moving on to the next step...</p>`,
        }[feeder.state];

        return html` <df-step-layout title="Check feeder"> ${parts} </df-step-layout> `;
    }

    private _renderFeeder({ name, nozzle, part, photon_address, pick_xyz }: CheckFeeder) {
        const [x, y, z] = pick_xyz ?? [0, 0, 0];

        return html`<gl-panel part="pending" title="Feeder" icon="mystery">
            <gl-stack>
                <gl-field label="Name">
                    <gl-text-input readonly value="${name}"></gl-text-input>
                </gl-field>
                <gl-field label="Slot">
                    <gl-text-input readonly value="${photon_address ?? "unknown"}"></gl-text-input>
                </gl-field>
                <gl-field label="Nozzle">
                    <gl-text-input readonly value="${nozzle}"></gl-text-input>
                </gl-field>
                <gl-field label="Part">
                    <gl-text-input readonly value="${part}"></gl-text-input>
                </gl-field>
                <gl-field label="X">
                    <gl-text-input readonly value="${Formatters.mm(x, 3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Y">
                    <gl-text-input readonly value="${Formatters.mm(y, 3)}" suffix="mm"></gl-text-input>
                </gl-field>
                <gl-field label="Z">
                    <gl-text-input readonly value="${Formatters.mm(z, 3)}" suffix="mm"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }
}
