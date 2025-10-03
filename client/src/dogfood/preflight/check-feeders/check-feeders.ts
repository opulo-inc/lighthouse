/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { css, element, html, nothing } from "@glimmer/lit";
import { renderTable } from "@glimmer/workbenches/base";

import Formatters from "@glimmer/dogfood/common/formatters";
import { Buttons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";
import { store, type FeederSummary } from "./store";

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
        store.select(({ state, feeders }) => ({ state, feeders })),
    );

    private _buttons = new Buttons(this, store, {
        skip: {
            action: "skip",
            variant: "secondary",
        },
        prepare: {
            name: "continue",
            action: "prepare",
        },
        start: {
            name: "continue",
            action: "start",
        },
    });

    protected override render() {
        const { state, feeders } = this._state.get();
        const buttons = this._buttons.render;

        if (state == "checking") {
            return html`<df-check-feeder></df-check-feeder>`;
        }

        const feedersTable = this._renderFeedersTable(feeders);

        const parts = {
            initial: [
                html`<p>All feeders are ready. Would you like to check their feed locations?</p>`,
                feedersTable,
                buttons({ skip: true, prepare: true }),
            ],
            preparing: [html`<p>Initializing feeders...</p>`, buttons()],
            prepared: [
                html`<p>
                    Feeders initialized, press <strong>continue</strong> to begin checking feeder pick locations.
                </p>`,
                buttons(),
            ],
            checking: nothing,
            completed: nothing,
            skipped: nothing,
        }[state];

        return html` <df-step-layout title="Check feeders"> ${parts} </df-step-layout> `;
    }

    private _renderFeedersTable(feeders: Record<string, FeederSummary>) {
        return renderTable({
            headers: [
                "Name",
                "Part",
                "Nozzle",
                "Present",
                { text: "X", align: "right" },
                { text: "Y", align: "right" },
                { text: "Z", align: "right" },
            ],
            body: Object.values(feeders).map(({ name, part, nozzle, state, position }) => {
                const isPresent = state == "present" || state == "confirmed";
                const [x, y, z] = position ?? [0, 0, 0];
                return html`<tr>
                    <td>${name}</td>
                    <td>${part}</td>
                    <td>${nozzle}</td>
                    <td>${isPresent ? "Yes" : "No"}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(y)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(z)}</code>
                    </td>
                </tr>`;
            }),
        });
    }
}
