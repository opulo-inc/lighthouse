/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";

import { baseStepStyles } from "../components/step-layout";

import { cancelButtonDefinition, makeButtons } from "../components/buttons";
import type { CheckBoard, CheckBoards } from "./schema";
import { actions, store } from "./store";

import "../check-board/check-board";

@element
export class DfCheckBoards extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles, tableStyles];

    @watch(store.leaves.state)
    accessor _state!: CheckBoards["state"];

    @watch(store.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(store.leaves.check_boards)
    accessor _checkBoards!: CheckBoard[];

    @watch(store.leaves.busy)
    accessor _isBusy!: boolean;

    private _buttons = makeButtons(
        {
            skip: {
                action: actions.skip,
                variant: "secondary",
            },
            recheck: {
                action: actions.startCheckingBoards,
                variant: "accent",
            },
            confirm: {
                action: actions.confirm,
            },
            cancel: cancelButtonDefinition(actions.cancel),
        },
        () => this._isBusy,
    );

    protected override render() {
        const { _state, _isOptional, _checkBoards, _buttons } = this;

        if (_state == "checking_boards") {
            return html`<df-check-board></df-check-board>`;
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
                      _buttons.recheck(),
                      _buttons.skip(),
                  ]
                : [
                      html`<p>Finished checking all boards, make sure everything looks good before continuing!</p>`,
                      boardsTable,
                      _buttons.confirm(),
                  ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html`
            <df-step-layout title="Check boards">
                ${_buttons.cancel()} ${_buttons.busyIndicator()} ${parts}
            </df-step-layout>
        `;
    }

    private _renderBoardsTable(checkBoards: CheckBoard[]) {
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
                    ${checkBoards.map(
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
