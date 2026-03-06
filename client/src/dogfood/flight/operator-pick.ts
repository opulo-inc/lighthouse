/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import "@glimmer/dogfood/components/host-error";
import type { GlSwitch } from "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, nothing } from "@glimmer/lit";

import { Formatters } from "../common/formatters";
import type { Vec3 } from "../common/geometry";
import "../preflight/components/step-layout";

import styles from "./operator-pick.styles";
import type { Placement } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class DfOperatorPick extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @watch(isBusy)
    accessor _isBusy!: boolean;

    @watch(store.leaves.current_placement)
    accessor _placement!: Placement;

    override render() {
        const {
            _isBusy: isBusy,
            _placement: {
                board_name,
                name,
                state,
                part: { name: partName, nozzle, rotation_in_tape },
                feeder_name,
                pick_position,
                pick_count,
                takeover_reason,
                pick_result,
                feed_count,
                feed_info,
            },
        } = this;

        const isPicking = state === "picking";
        const isDiscarding = state === "discarding";
        const isSuccess = state === "picked";
        const isFailed = state === "pick_failed";
        const isDone = isSuccess || isFailed;
        const isPickTakeover = takeover_reason == "pick";

        const pickPosition: Vec3 = pick_position ?? [0, 0, 0];
        const [x, y, z] = pickPosition;
        const error = pick_result?.error ?? null;

        return html`<df-step-layout label="Operator pick">
            <gl-stack horizontal justify-content="center">
                <gl-stack part="details">
                    <gl-panel label="Pick details" icon="colorize">
                        <gl-badge slot="actions" variant="success" ?hidden=${!isSuccess}>Success</gl-badge>
                        <gl-badge slot="actions" variant="danger" ?hidden=${!isFailed}>Failed</gl-badge>
                        <gl-badge slot="actions" variant="secondary" ?hidden=${isDone}>Pending</gl-badge>
                        <gl-stack>
                            ${isFailed
                                ? html` <gl-host-error
                                      .label=${error?.message ?? "unknown error"}
                                      .error=${error?.error}></gl-host-error>`
                                : nothing}
                            <gl-field label="Pick position">
                                <label for="x">X</label>
                                <gl-text-input name="x" readonly value=${Formatters.mm(x)}></gl-text-input>
                                <label for="y">Y</label>
                                <gl-text-input name="y" readonly value=${Formatters.mm(y)}></gl-text-input>
                                <label for="z">Z</label>
                                <gl-text-input name="z" readonly value=${Formatters.mm(z)} suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Feeder">
                                <gl-text-input readonly value="${feed_info?.feeder_type ?? ""}"></gl-text-input>
                                <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Part">
                                <gl-text-input readonly value="${partName}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Nozzle">
                                <gl-text-input readonly value="${nozzle}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Total initial part rotation">
                                <gl-text-input
                                    readonly
                                    value=${Formatters.degrees(feed_info?.initial_rotation ?? 0)}
                                    suffix="°"></gl-text-input>
                            </gl-field>
                            <gl-field label="Part rotation in tape">
                                <gl-text-input readonly value="${rotation_in_tape}" suffix="°"></gl-text-input>
                            </gl-field>
                            <gl-field label="Pick attempts">
                                <gl-text-input readonly value="${pick_count}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Feed attempts">
                                <gl-text-input readonly value="${feed_count}"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>

                    <gl-panel label="Placement details" icon="memory">
                        <gl-stack>
                            <gl-field label="Board">
                                <gl-text-input readonly value="${board_name}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Placement">
                                <gl-text-input readonly value="${name}"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </gl-panel>
                </gl-stack>

                <df-jogger-xyz
                    part="controls"
                    .position=${pickPosition}
                    .adjustPosition=${actions.adjustPickPosition}
                    label="Controls">
                    <gl-stack slot="extras" spacing="3" class="long-buttons">
                        <gl-field label="Vacuum">
                            <gl-switch
                                name="vacuum"
                                @change=${this._handleVacuumToggled}
                                checked
                                ?disabled=${isBusy}></gl-switch>
                        </gl-field>
                        <gl-button
                            name="move_to_initial_pick_position"
                            variant="primary"
                            quiet
                            ?disabled=${isBusy}
                            @--button-click=${actions.moveToInitialPickPosition}>
                            Move to initial pick position
                        </gl-button>
                        <gl-button variant="accent" quiet ?disabled=${isBusy} @--button-click=${actions.discard}>
                            Discard
                        </gl-button>
                    </gl-stack>
                </df-jogger-xyz>

                <gl-panel part="actions" label="Actions" icon="prompt_suggestion">
                    <gl-badge slot="actions" variant="accent" ?hidden=${!isDiscarding}>Discarding...</gl-badge>
                    <gl-badge slot="actions" variant="accent" ?hidden=${!isPicking}>Picking...</gl-badge>
                    <gl-icon slot="actions" spin ?hidden=${!isBusy}></gl-icon>
                    <gl-stack spacing="3" class="long-buttons">
                        <gl-button
                            variant="success"
                            icon="check"
                            ?disabled=${isBusy}
                            @--button-click=${actions.confirmPicked}>
                            ${isPickTakeover ? "Confirm picked" : "Confirm picked, start aligning"}
                        </gl-button>
                        <gl-button
                            variant="danger"
                            icon="block"
                            ?disabled=${isBusy}
                            @--button-click=${actions.abandonPick}>
                            Abandon pick
                        </gl-button>
                        <gl-button
                            variant="accent"
                            quiet
                            icon="colorize"
                            ?disabled=${isBusy}
                            @--button-click=${actions.retryPick}>
                            Retry pick
                        </gl-button>
                        <gl-button
                            variant="accent"
                            quiet
                            icon="cookie"
                            ?disabled=${isBusy}
                            @--button-click=${actions.retryFeed}>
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
