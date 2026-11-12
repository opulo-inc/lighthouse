/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";

import "./board";
import type { BoardCheckWithoutFiducials, Check } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class PfBoards extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles, tableStyles];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(store.leaves.boards)
    accessor _boards!: BoardCheckWithoutFiducials[];

    @watch(isBusy)
    accessor _isBusy!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                label: "Skip all",
                action: actions.skip,
                variant: "accent",
            },
            continue: {
                action: actions.startChecking,
                variant: "primary",
            },
            confirm: {
                action: actions.confirm,
            },
        },
        {
            busy: () => this._isBusy,
        },
    );

    protected override render() {
        const { _state, _isOptional, _boards: _checkBoards, _buttons } = this;

        if (_state == "checking_boards") {
            return html`<pf-board></pf-board>`;
        }

        const boardsTable = this._renderBoardsTable(_checkBoards);

        const parts = {
            initial: html`<p>Initializating...</p>`,
            ready: _isOptional
                ? [
                      html`<p>
                          All boards and fiducials have been previously checked, would you like to re-check them or
                          skip?
                      </p>`,
                      boardsTable,
                      _buttons.skip(),
                      _buttons.continue(),
                  ]
                : [
                      html`<p>Finished checking all boards, make sure everything looks good before continuing!</p>`,
                      boardsTable,
                      _buttons.confirm(),
                  ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html` <df-step-layout label="Check boards"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout> `;
    }

    private _renderBoardsTable(boards: BoardCheckWithoutFiducials[]) {
        return html`<div class="table-scroll-x">
            <table class="is-full-width has-fitted-columns">
                <caption>
                    Boards
                </caption>
                <thead>
                    <tr>
                        <th class="grow">Name</th>
                        <th align="right">Measured</th>
                        <th align="right">Ready</th>
                        <th align="right">Fiducials</th>
                        <th align="right">Position</th>
                    </tr>
                </thead>
                <tbody>
                    ${boards.map(
                        ({
                            name,
                            position: [x, y],
                            rotation,
                            num_fiducials,
                            is_ready_for_flight,
                            has_calculated_pose,
                        }) =>
                            html`<tr>
                                <td class="grow">${name}</td>
                                <td align="right"><gl-icon>${has_calculated_pose ? "check" : "close"}</gl-icon></td>
                                <td align="right"><gl-icon>${is_ready_for_flight ? "check" : "close"}</gl-icon></td>
                                <td align="right">${num_fiducials}</td>
                                <td align="right">
                                    <code
                                        >${Formatters.mm(x)}, ${Formatters.mm(y)} mm
                                        ${Formatters.degrees(rotation)}°</code
                                    >
                                </td>
                            </tr>`,
                    )}
                </tbody>
            </table>
        </div>`;
    }
}
