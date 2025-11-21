/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { css, element, html } from "@glimmer/lit";
import { renderTable } from "@glimmer/workbenches/base";

import Formatters from "@glimmer/dogfood/common/formatters";
import type { CheckFeeder } from "../check-feeder/schema";
import { Buttons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";
import { store } from "./store";

@element
export class DfCheckFeeders extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        baseStepStyles,
        tableStyles,
        css`
            table {
                max-width: var(--size-container-6);
            }
        `,
    ];

    private _state = useSelector(
        this,
        store.select(({ state, checks, is_optional }) => ({ state, checks, is_optional })),
    );

    private _buttons = new Buttons(this, store, {
        skip: {
            action: "skip",
            variant: "secondary",
        },
        recheck: {
            name: "check",
            action: "startChecking",
        },
        confirm: {
            name: "confirm",
            action: "confirm",
        },
    });

    protected override render() {
        const { state, checks, is_optional } = this._state.get();
        const buttons = this._buttons.render;

        if (state == "checking") {
            return html`<df-check-feeder></df-check-feeder>`;
        }

        const feedersTable = this._renderFeedersTable(checks);

        const parts = {
            initial: html`<p>Initializating...</p>`,
            preparing: [html`<p>Checking which feeders are present...</p>`, buttons()],
            prepared: html`<p>Feeders initialized, checking first feeder...</p>`,
            ready: is_optional
                ? [
                      html`<p>All feeders are present and ready to go, would you like to re-check them or skip?</p>`,
                      feedersTable,
                      buttons({ skip: true, recheck: true }),
                  ]
                : [
                      html`<p>Finished checking all feeders, make sure everything looks good before continuing!</p>`,
                      feedersTable,
                      buttons({ confirm: true }),
                  ],
            checking: html`<p>Checking feeders...</p>`,
            done: html`<p>Done, moving on to the next step...</p>`,
        }[state];

        return html` <df-step-layout title="Check feeders"> ${parts} </df-step-layout> `;
    }

    private _renderFeedersTable(feeders: CheckFeeder[]) {
        return renderTable({
            headers: [
                "Name",
                "Slot",
                "Nozzle",
                "Part",
                { text: "Pitch", align: "right" },
                { text: "Rotation", align: "right" },
                { text: "Pick XYZ", align: "right" },
            ],
            body: Object.values(feeders).map(
                ({ name, part, photon_address, nozzle, pick_xyz, rotation_in_tape, feed_distance_mm }) => {
                    const [x, y, z] = pick_xyz ?? [0, 0, 0];
                    return html`<tr>
                        <td>${name}</td>
                        <td>${photon_address}</td>
                        <td>${nozzle}</td>
                        <td>${part}</td>
                        <td align="right">${Formatters.mm(feed_distance_mm)}mm</td>
                        <td align="right">${Formatters.degrees(rotation_in_tape)}°</td>
                        <td align="right">
                            <code>${Formatters.mm(x)}, ${Formatters.mm(y)}, ${Formatters.mm(z)}</code>
                        </td>
                    </tr>`;
                },
            ),
        });
    }
}
