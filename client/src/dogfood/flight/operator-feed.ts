/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/dogfood/components/host-error";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html } from "@glimmer/lit";

import { watch } from "@glimmer/common/yrsa";
import { Formatters } from "../common/formatters";
import "../preflight/components/step-layout";
import styles from "./operator-feed.styles";
import type { Placement } from "./schema";
import { actions, selectors } from "./store";

@element
export class DfOperatorFeed extends GlimmerElement {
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
                feed_result,
                feeder_name,
                pick_position,
                feed_count,
                fed_part,
            },
        } = this;

        const [x, y, z] = pick_position ?? [0, 0, 0];
        const error = feed_result?.error ?? null;

        return html`<df-step-layout title="Operator feed">
            <gl-stack horizontal>
                <gl-stack part="details">
                    <gl-panel title="Feed details" icon="cookie">
                        ${fed_part
                            ? html`<gl-badge slot="actions" variant="success">Success</gl-badge>`
                            : html`<gl-badge slot="actions" variant="danger">Failed</gl-badge>`}
                        <gl-stack>
                            ${fed_part
                                ? html`
                                      <gl-field label="Feeder">
                                          <gl-text-input readonly value="${fed_part?.feeder_type}"></gl-text-input>
                                          <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                                      </gl-field>
                                      <gl-field label="Pick location">
                                          <label for="x">X</label>
                                          <gl-text-input name="x" readonly value=${Formatters.mm(x)}></gl-text-input>
                                          <label for="y">Y</label>
                                          <gl-text-input name="y" readonly value=${Formatters.mm(y)}></gl-text-input>
                                          <label for="z">Z</label>
                                          <gl-text-input
                                              name="z"
                                              readonly
                                              value=${Formatters.mm(z)}
                                              suffix="mm"></gl-text-input>
                                      </gl-field>
                                  `
                                : html` <gl-host-error
                                          title=${error?.message ?? "unknown error"}
                                          .error=${error?.error}></gl-host-error>
                                      <gl-field label="Feeder">
                                          <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                                      </gl-field>`}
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
                    <gl-stack spacing="3">
                        <gl-button
                            variant="success"
                            icon="check"
                            ?disabled=${!!error}
                            @--button-click=${actions.confirmFed}>
                            Confirm fed
                        </gl-button>
                        <gl-button variant="danger" icon="block" @--button-click=${actions.abandonFeed}>
                            Abandon feed
                        </gl-button>
                        <gl-button variant="accent" quiet icon="cookie" @--button-click=${actions.retryFeed}>
                            Retry feed
                        </gl-button>
                    </gl-stack>
                </gl-panel>
            </gl-stack>
        </df-step-layout>`;
    }
}
