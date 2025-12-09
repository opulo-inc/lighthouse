/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html } from "@glimmer/lit";

import { baseStepStyles } from "../components/step-layout";
import { actions, store } from "./store";

import type { CheckBoard, CheckFiducial } from "./schema";

import Formatters from "@glimmer/dogfood/common/formatters";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { cancelButtonDefinition, makeButtons } from "../components/buttons";

import "../check-board-fiducial/check-board-fiducial";

@element
export class DfCheckBoard extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles, tableStyles];

    @watch(store.leaves.state)
    accessor _state!: CheckBoard["state"];

    @watch(store.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(store.leaves.name)
    accessor _name!: string;

    @watch(store.leaves.position)
    accessor _position!: Vec2;

    @watch(store.leaves.rotation)
    accessor _rotation!: number;

    @watch(store.leaves.fiducials)
    accessor _fiducials!: CheckFiducial[];

    @watch(store.leaves.busy)
    accessor _isBusy!: boolean;

    private _buttons = makeButtons(
        {
            skip: {
                action: actions.skip,
                variant: "secondary",
            },
            recheck: {
                action: actions.startCheckingFiducials,
                variant: "accent",
            },
            confirm: {
                action: actions.confirm,
            },
            cancel: cancelButtonDefinition(actions.cancel),
        },
        () => this._isBusy,
    );

    protected override render(): unknown {
        const { _state, _isOptional, _buttons } = this;

        if (_state == "checking_fiducials") {
            return html`<df-check-board-fiducial></df-check-board-fiducial>`;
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

        return html`
            <df-step-layout title="Check board">
                ${_buttons.cancel()} ${_buttons.busyIndicator()} ${parts}
            </df-step-layout>
        `;
    }

    private _renderInfo() {
        const {
            _name,
            _position: [x, y],
            _rotation,
            _fiducials,
        } = this;
        return html`<table class="is-full-width">
                <thead>
                    <tr>
                        <th>Board</th>
                        <th align="right">Position</th>
                        <th align="right">Rotation</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>${_name}</td>
                        <td align="right"><code>${Formatters.mm(x)}, ${Formatters.mm(y)} mm</code></td>
                        <td align="right"><code>${Formatters.degrees(_rotation)}°</code></td>
                    </tr>
                </tbody>
            </table>
            <table class="is-full-width">
                <thead>
                    <tr>
                        <th>Fiducial</th>
                        <th align="right">Board position</th>
                        <th align="right">Initial position</th>
                        <th align="right">Confirmed position</th>
                    </tr>
                </thead>
                <tbody>
                    ${_fiducials.map(
                        ({
                            name,
                            board_position: [bx, by],
                            initial_position,
                            position,
                            was_manual,
                            was_skipped,
                        }) => html`
                            <tr>
                                <td>${name}</td>
                                <td align="right">
                                    <code>${Formatters.mm(bx)}, ${Formatters.mm(by)} mm</code>
                                </td>
                                <td align="right">
                                    <code>
                                        ${Formatters.mm(initial_position?.[0])}, ${Formatters.mm(initial_position?.[1])}
                                        mm
                                    </code>
                                </td>
                                <td align="right">
                                    <code>${Formatters.mm(position?.[0])}, ${Formatters.mm(position?.[1])} mm</code>
                                </td>
                            </tr>
                        `,
                    )}
                </tbody>
            </table> `;
    }
}
