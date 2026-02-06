/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/dogfood/components/host-error";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, nothing } from "@glimmer/lit";

import { watch } from "@glimmer/common/yrsa";
import type { GlSwitch } from "@glimmer/elements";
import { Formatters } from "../common/formatters";
import type { Vec3 } from "../common/geometry";
import "../preflight/components/step-layout";
import styles from "./operator-pick.styles";
import type { Placement } from "./schema";
import { actions, selectors } from "./store";

@element
export class DfOperatorPick extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @watch(selectors.currentPlacement)
    accessor _placement!: Placement;

    override render() {
        const {
            _placement: {
                board_name,
                name,
                part,
                nozzle,
                rotation_in_tape,
                feeder_name,
                pick_position,
                pick_count,
                picked_part,
                pick_result,
                feed_count,
                fed_part,
            },
        } = this;

        const pickPosition: Vec3 = pick_position ?? [0, 0, 0];
        const [x, y, z] = pickPosition;
        const error = pick_result?.error ?? null;

        return html`<df-step-layout title="Operator pick">
            <gl-stack horizontal>
                <gl-stack part="details">
                    <gl-panel title="Pick details" icon="colorize">
                        ${picked_part
                            ? html`<gl-badge slot="actions" variant="success">Success</gl-badge>`
                            : html`<gl-badge slot="actions" variant="danger">Failed</gl-badge>`}
                        <gl-stack>
                            ${picked_part
                                ? nothing
                                : html` <gl-host-error
                                      title=${error?.message ?? "unknown error"}
                                      .error=${error?.error}></gl-host-error>`}

                            <gl-field label="Pick location">
                                <label for="x">X</label>
                                <gl-text-input name="x" readonly value=${Formatters.mm(x)}></gl-text-input>
                                <label for="y">Y</label>
                                <gl-text-input name="y" readonly value=${Formatters.mm(y)}></gl-text-input>
                                <label for="z">Z</label>
                                <gl-text-input name="z" readonly value=${Formatters.mm(z)} suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Feeder">
                                <gl-text-input readonly value="${fed_part?.feeder_type ?? ""}"></gl-text-input>
                                <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Pick attempts">
                                <gl-text-input readonly value="${pick_count}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Feed attempts">
                                <gl-text-input readonly value="${feed_count}"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>

                    <gl-panel title="Placement details" icon="memory">
                        <gl-stack>
                            <gl-field label="Board">
                                <gl-text-input readonly value="${board_name}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Placement">
                                <gl-text-input readonly value="${name}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Part">
                                <gl-text-input readonly value="${part}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Nozzle">
                                <gl-text-input readonly value="${nozzle}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Rotation in tape">
                                <gl-text-input readonly value="${rotation_in_tape}" suffix="°"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>
                </gl-stack>

                <df-jogger-xyz
                    part="controls"
                    .position=${pickPosition}
                    .adjustPosition=${actions.adjustPickPosition}
                    title="Controls">
                    <gl-stack slot="extras" spacing="3" class="long-buttons">
                        <gl-field label="Vacuum">
                            <gl-switch name="vacuum" @change=${this._handleVacuumToggled} checked></gl-switch>
                        </gl-field>
                        <gl-button
                            name="move_to_initial_pick_position"
                            variant="primary"
                            quiet
                            @--button-click=${actions.moveToInitialPickPosition}>
                            Move to initial pick position
                        </gl-button>
                        <gl-button variant="accent" quiet @--button-click=${actions.discard}> Discard </gl-button>
                    </gl-stack>
                </df-jogger-xyz>

                <gl-panel part="actions" title="Actions" icon="prompt_suggestion">
                    <gl-stack spacing="3" class="long-buttons">
                        <gl-button variant="success" icon="check" @--button-click=${actions.confirmPicked}>
                            Confirm picked
                        </gl-button>
                        <gl-button variant="danger" icon="block" @--button-click=${actions.abandonPick}>
                            Abandon pick
                        </gl-button>
                        <gl-button variant="accent" quiet icon="colorize" @--button-click=${actions.retryPick}>
                            Retry pick
                        </gl-button>
                        <gl-button variant="accent" quiet icon="cookie" @--button-click=${actions.retryFeed}>
                            Retry feed
                        </gl-button>
                    </gl-stack>
                </gl-panel>
            </gl-stack>
        </df-step-layout>`;
    }

    private async _handleVacuumToggled(e: Event) {
        const checked = (e.target as GlSwitch).checked;
        const action = checked ? actions.enableVacuum : actions.disableVacuum;
        return await action();
    }
}
