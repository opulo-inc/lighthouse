/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import type { Vec3 } from "@glimmer/dogfood/common/geometry";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { css, element, html, nothing } from "@glimmer/lit";
import { renderTable } from "@glimmer/workbenches/base";

import { Buttons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";

import { store, type Board } from "./store";

import Formatters from "@glimmer/dogfood/common/formatters";
import "../check-board/check-board";

@element
export class DfCheckBoards extends GlimmerElement {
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
        store.select(
            ({
                state,
                pending: {
                    initial: { boards },
                },
            }) => ({ state, boards }),
        ),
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
    });

    protected override render() {
        const { state, boards } = this._state.get();
        const buttons = this._buttons.render;

        if (state == "checking") {
            return html`<df-check-board></df-check-board>`;
        }

        const boardsTable = this._renderBoardsTable(boards);

        const parts = {
            initial: [
                html`<p>All boards are ready. Would you like to re-locate them?</p>`,
                boardsTable,
                buttons({ skip: true, start: true }),
            ],
            checking: nothing,
            completed: nothing,
            skipped: nothing,
        }[state];

        return html`<df-step-layout title="Check boards"> ${parts} </df-step-layout>`;
    }

    private _renderBoardsTable(boards: Record<string, Board>) {
        return renderTable({
            headers: [
                "Name",
                "Fiducials",
                { text: "X", align: "right" },
                { text: "Y", align: "right" },
                { text: "Z", align: "right" },
                { text: "Rotation", align: "right" },
            ],
            body: Object.values(boards).map(({ name, fiducials, pose }) => {
                // TODO: Derive these values from the measured pose.
                const measuredXYZ: Vec3 = [1, 2, 3];
                const measuredRotation = 0;

                const [x, y, z] = measuredXYZ;

                return html`<tr>
                    <td>${name}</td>
                    <td>${Object.keys(fiducials).length}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(y)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(z)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.degrees(measuredRotation)}°</code>
                    </td>
                </tr>`;
            }),
        });
    }
}
