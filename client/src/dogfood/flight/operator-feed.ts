/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/dogfood/components/host-error";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, nothing } from "@glimmer/lit";

import { watch } from "@glimmer/common/yrsa";
import { Formatters } from "../common/formatters";
import "../preflight/components/step-layout";
import styles from "./operator-feed.styles";
import type { Placement } from "./schema";
import { actions, promises, store } from "./store";

@element
export class DfOperatorFeed extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @watch(promises.leaves.busy)
    accessor _promisesBusy!: boolean;

    @watch(store.leaves.current_placement)
    accessor _placement!: Placement;

    override render() {
        const {
            _promisesBusy: isBusy,
            _placement: {
                board_name,
                name,
                part,
                state,
                nozzle,
                rotation_in_tape,
                feed_result,
                feeder_name,
                pick_position,
                feed_count,
                fed_part,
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

        return html`<df-step-layout title="Operator feed">
            <gl-stack horizontal>
                <gl-stack part="details">
                    <gl-panel title="Feed details" icon="cookie">
                        <gl-badge slot="actions" variant="success" ?hidden=${!isSuccess}>Success</gl-badge>
                        <gl-badge slot="actions" variant="danger" ?hidden=${!isFailed}>Failed</gl-badge>
                        <gl-badge slot="actions" variant="secondary" ?hidden=${isDone}>Pending</gl-badge>
                        <gl-stack>
                            ${isFailed
                                ? html` <gl-host-error
                                      title=${error?.message ?? "unknown error"}
                                      .error=${error?.error}></gl-host-error>`
                                : nothing}
                            <gl-field label="Feeder">
                                <gl-text-input readonly value="${fed_part?.feeder_type ?? ""}"></gl-text-input>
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

                <gl-panel part="actions" title="Actions" icon="prompt_suggestion">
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
