/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";

import { defineButtons } from "../components/buttons";
import { baseStepStyles } from "../components/step-layout";

import type { BoardCheck, FiducialCheck } from "./schema";
import { boardActions, boardStore } from "./store";

import { hostStore } from "@glimmer/dogfood/stores";
import "./fiducial";

@element
export class PfBoard extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles, tableStyles];

    @watch(boardStore.leaves.state)
    accessor _state!: BoardCheck["state"];

    @watch(boardStore.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(boardStore.leaves.name)
    accessor _name!: string;

    @watch(boardStore.leaves.position)
    accessor _position!: Vec2;

    @watch(boardStore.leaves.rotation)
    accessor _rotation!: number;

    @watch(boardStore.leaves.fiducials)
    accessor _fiducials!: FiducialCheck[];

    @watch(hostStore.leaves.busy)
    accessor _hostBusy!: boolean;

    private _buttons = defineButtons(
        {
            skip: {
                action: boardActions.skip,
                variant: "secondary",
            },
            recheck: {
                action: boardActions.startChecking,
                variant: "accent",
            },
            confirm: {
                action: boardActions.confirm,
            },
        },
        {
            busy: () => this._hostBusy,
        },
    );

    protected override render(): unknown {
        const { _state, _isOptional, _buttons } = this;

        if (_state == "checking_fiducials") {
            return html`<pf-fiducial></pf-fiducial>`;
        }

        const infoPart = this._renderInfo();

        const parts = {
            initial: html`<p>Initializating...</p>`,
            ready: _isOptional
                ? [
                      html`<p>All fiducials have been previously checked, would you like to re-check them or skip?</p>`,
                      infoPart,
                      _buttons.recheck(),
                      _buttons.skip(),
                  ]
                : [
                      html`<p>Finished checking all fiducials, make sure everything looks good before continuing!</p>`,
                      infoPart,
                      _buttons.confirm(),
                  ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html` <df-step-layout title="Check board"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout> `;
    }

    private _renderInfo() {
        const {
            _name,
            _position: [x, y],
            _rotation,
            _fiducials: _checkFiducials,
        } = this;
        return html`
            <table class="is-full-width has-fitted-columns">
                <caption>
                    Board
                </caption>
                <thead>
                    <tr>
                        <th class="grow">Name</th>
                        <th align="right">Position</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td class="grow">${_name}</td>
                        <td align="right">
                            <code>${Formatters.mm(x)}, ${Formatters.mm(y)} mm, ${Formatters.degrees(_rotation)}°</code>
                        </td>
                    </tr>
                </tbody>
            </table>
            <div class="table-scroll-x">
                <table class="is-full-width has-fitted-columns">
                    <caption>
                        Fiducials
                    </caption>
                    <thead>
                        <tr>
                            <th class="grow">Name</th>
                            <th align="right">Board position</th>
                            <th align="right">Initial position</th>
                            <th align="right">Confirmed position</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${_checkFiducials.map(
                            ({ name, board_position: [bx, by], initial_position, position }) => html`
                                <tr>
                                    <td class="grow">${name}</td>
                                    <td align="right">
                                        <code>${Formatters.mm(bx)}, ${Formatters.mm(by)} mm</code>
                                    </td>
                                    <td align="right">
                                        <code>
                                            ${Formatters.mm(initial_position?.[0])},
                                            ${Formatters.mm(initial_position?.[1])} mm
                                        </code>
                                    </td>
                                    <td align="right">
                                        <code>${Formatters.mm(position?.[0])}, ${Formatters.mm(position?.[1])} mm</code>
                                    </td>
                                </tr>
                            `,
                        )}
                    </tbody>
                </table>
            </div>
        `;
    }
}
