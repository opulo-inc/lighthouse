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

import "./feeder";
import type { Check, FeederCheck } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class PfFeeders extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles, tableStyles];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.is_optional)
    accessor _isOptional!: boolean;

    @watch(store.leaves.feeders)
    accessor _feeders!: FeederCheck[];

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
        const { _state, _isOptional, _feeders: _checkFeeders, _buttons } = this;

        if (_state == "checking_feeders") {
            return html`<pf-feeder></pf-feeder>`;
        }

        const feedersTable = this._renderFeedersTable(_checkFeeders);

        const parts = {
            initial: html`<p>Initializating...</p>`,
            checking_presence: html`<p>Checking which feeders are present...</p>`,
            ready: _isOptional
                ? [
                      html`<p>All feeders are present and ready to go, would you like to re-check them or skip?</p>`,
                      feedersTable,
                      _buttons.skip(),
                      _buttons.continue(),
                  ]
                : [
                      html`<p>Finished checking all feeders, make sure everything looks good before continuing!</p>`,
                      feedersTable,
                      _buttons.confirm(),
                  ],
            done: html`<p>Done!</p>`,
        }[_state];

        return html` <df-step-layout label="Check feeders"> ${_buttons.cancelAndBusy()} ${parts} </df-step-layout> `;
    }

    private _renderFeedersTable(feeders: FeederCheck[]) {
        return html`<div class="table-scroll-x">
            <table class="is-full-width has-fitted-columns">
                <caption>
                    Feeders
                </caption>
                <thead>
                    <tr>
                        <th class="slot">Slot</th>
                        <th class="name grow">Name</th>
                        <th class="part grow" align="right">Part</th>
                        <th class="nozzle" align="right">Nozzle</th>
                        <th class="pitch" align="right">Pitch</th>
                        <th class="part-rotation" align="right">Part rotation</th>
                        <th class="pick-position" align="right">Pick position</th>
                    </tr>
                </thead>
                <tbody>
                    ${feeders.map(
                        ({
                            name,
                            part,
                            photon_address,
                            nozzle,
                            pick_position: pick_xyz,
                            rotation_in_tape,
                            feed_distance_mm,
                        }) => {
                            const [x, y, z] = pick_xyz ?? [0, 0, 0];
                            return html`<tr>
                                <td class="slot">${photon_address}</td>
                                <td class="name grow">${name}</td>
                                <td class="part grow" align="right">${part}</td>
                                <td class="nozzle" align="right">${nozzle}</td>
                                <td class="pitch" align="right">${Formatters.mm(feed_distance_mm)} mm</td>
                                <td class="part-rotation" align="right">${Formatters.degrees(rotation_in_tape)} °</td>
                                <td class="pick-position" align="right">
                                    <code>${Formatters.mm(x)}, ${Formatters.mm(y)}, ${Formatters.mm(z)} mm</code>
                                </td>
                            </tr>`;
                        },
                    )}
                </tbody>
            </table>
        </div>`;
    }
}
