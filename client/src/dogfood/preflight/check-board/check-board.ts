/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";

import { Buttons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";
import { store, type PosedBoard } from "./store";

import "../check-board-fiducial/check-board-fiducial";

@element
export class DfCheckBoard extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles];

    private _store = useSelector(
        this,
        store.select(({ state, initial, posed }) => ({ state, initial, posed })),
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
        const {
            state,
            initial: { name },
            posed,
        } = this._store.get();

        if (state == "pending") {
            return html`<df-check-board-fiducial></df-check-board-fiducial>`;
        }

        const buttons = this._buttons.render;

        const parts = {
            initial: [
                // TODO: Show board info.
                html`<p>Do you want to re-locate board <strong>${name}</strong>?</p>`,
                buttons({ skip: true, start: true }),
            ],
            posed: [
                html`<p>Board <strong>${name}</strong> located, double check location to continue.</p>`,
                buttons({ confirm: true }),
                posed ? this._renderPosed(posed) : nothing,
            ],
            skipped: {},
            confirmed: {},
        }[state];

        return html` <df-step-layout title="Check board"> ${parts} </df-step-layout> `;
    }

    private _renderPosed({ initial: { name }, pose }: PosedBoard) {
        /* TODO: Display board position and rotation in a friendlier format. It probably makes more sense for the host
         to send over a summary of the board pose rather than just its matrix, since there could be differences in how
         the client & host derive position & rotation */

        const world = pose.world.forward;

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
