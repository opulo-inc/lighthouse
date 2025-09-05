/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";

import "../check-board-fiducial/check-board-fiducial";
import { Buttons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";

import { store, type Board } from "./store";

@element
export class DfCheckBoard extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _store = useSelector(
        this,
        store.select(({ state, initial, pending }) => ({ state, initial, pending })),
    );

    private _buttons = new Buttons(this, store, {
        skip: {
            action: "skip",
            variant: "secondary",
        },
        start: {
            action: "start",
            name: "continue",
        },
        confirm: {
            action: "confirm",
        },
    });

    protected override render(): unknown {
        const { state, initial, pending } = this._store.get();

        if (state == "checking") {
            return html`<df-check-board-fiducial></df-check-board-fiducial>`;
        }

        const buttons = this._buttons.render;

        const parts = {
            initial: [
                // TODO: Show board info.
                html`<p>Do you want to re-locate board <strong>${initial.name}</strong>?</p>`,
                buttons({ skip: true, start: true }),
            ],
            pending: [
                html`<p>Board <strong>${pending?.name}</strong> located, double check location to continue.</p>`,
                buttons({ confirm: true }),
                pending ? this._renderPending(pending) : nothing,
            ],
            skipped: {},
            confirmed: {},
        }[state];

        return html` <df-step-layout title="Check board"> ${parts} </df-step-layout> `;
    }

    private _renderPending({ name, measured_pose }: Board) {
        /* TODO: Display board position and rotation in a friendlier format. It probably makes more sense for the host
         to send over a summary of the board pose rather than just its matrix, since there could be differences in how
         the client & host derive position & rotation */

        if (!measured_pose) {
            return nothing;
        }

        const world = measured_pose.world.forward;

        return html`<gl-panel part="pending" title="Board location" icon="mystery">
            <gl-stack>
                <gl-field label="Name">
                    <gl-text-input readonly value=${name}></gl-text-input>
                </gl-field>
                <gl-field label="Matrix">
                    <gl-text-input readonly value="${world[0].toFixed(2)}"></gl-text-input>
                    <gl-text-input readonly value="${world[1].toFixed(2)}"></gl-text-input>
                    <gl-text-input readonly value="${world[2].toFixed(2)}"></gl-text-input>
                </gl-field>
                <gl-field>
                    <gl-text-input readonly value="${world[3].toFixed(2)}"></gl-text-input>
                    <gl-text-input readonly value="${world[4].toFixed(2)}"></gl-text-input>
                    <gl-text-input readonly value="${world[5].toFixed(2)}"></gl-text-input>
                </gl-field>
                <gl-field>
                    <gl-text-input readonly value="${world[6].toFixed(2)}"></gl-text-input>
                    <gl-text-input readonly value="${world[7].toFixed(2)}"></gl-text-input>
                    <gl-text-input readonly value="${world[8].toFixed(2)}"></gl-text-input>
                </gl-field>
            </gl-stack>
        </gl-panel>`;
    }
}
