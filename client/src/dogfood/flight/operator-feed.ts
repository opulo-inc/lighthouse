/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { Formatters } from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/components/host-error";
import "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, nothing } from "@glimmer/lit";

import styles from "./operator-feed.styles";
import type { Placement } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class DfOperatorFeed extends GlimmerElement {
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
                part: { name: partName, nozzle, rotation_in_tape },
                state,
                feed_result,
                feeder_name,
                pick_position,
                feed_count,
                feed_info,
                takeover_reason,
            },
        } = this;

        const [x, y, z] = pick_position ?? [0, 0, 0];
        const error = feed_result?.error ?? null;

        const isFeeding = state === "feeding";
        const isDiscarding = state === "discarding";
        const isSuccess = state === "fed";
        const isFailed = state === "feed_failed";
        const isDone = isSuccess || isFailed;
        const isFeedTakeover = takeover_reason == "feed";

        return html`<df-step-layout label="Operator feed">
            <gl-stack horizontal justify-content="center">
                <gl-stack part="details">
                    <gl-panel label="Feed details" icon="cookie">
                        <gl-badge slot="actions" variant="success" ?hidden=${!isSuccess}>Success</gl-badge>
                        <gl-badge slot="actions" variant="danger" ?hidden=${!isFailed}>Failed</gl-badge>
                        <gl-badge slot="actions" variant="secondary" ?hidden=${isDone}>Pending</gl-badge>
                        <gl-stack>
                            ${isFailed
                                ? html` <gl-host-error
                                      .label=${error?.message ?? "unknown error"}
                                      .error=${error?.error}></gl-host-error>`
                                : nothing}
                            <gl-field label="Feeder">
                                <gl-text-input readonly value="${feed_info?.feeder_type ?? ""}"></gl-text-input>
                                <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Pick location">
                                <label for="x">X</label>
                                <gl-text-input name="x" readonly value=${Formatters.mm(x)}></gl-text-input>
                                <label for="y">Y</label>
                                <gl-text-input name="y" readonly value=${Formatters.mm(y)}></gl-text-input>
                                <label for="z">Z</label>
                                <gl-text-input name="z" readonly value=${Formatters.mm(z)} suffix="mm"></gl-text-input>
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

                <gl-panel part="actions" label="Actions" icon="prompt_suggestion">
                    <gl-badge slot="actions" variant="accent" ?hidden=${!isDiscarding}>Discarding</gl-badge>
                    <gl-badge slot="actions" variant="accent" ?hidden=${!isFeeding}>Feeding</gl-badge>
                    <gl-icon slot="actions" spin ?hidden=${!isBusy}></gl-icon>
                    <gl-stack spacing="3" class="long-buttons">
                        <gl-button
                            variant="success"
                            icon="check"
                            ?disabled=${!!error || isBusy}
                            @--button-click=${actions.confirmFed}>
                            ${isFeedTakeover ? "Confirm fed" : "Confirm fed, start picking"}
                        </gl-button>
                        <gl-button
                            variant="danger"
                            icon="block"
                            ?disabled=${isBusy}
                            @--button-click=${actions.abandonFeed}>
                            Abandon feed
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
}
