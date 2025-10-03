/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import "@glimmer/dogfood/components/host-error";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html } from "@glimmer/lit";

import type { ButtonClickEvent } from "@glimmer/elements";
import styles from "./review-feed.styles";
import { store } from "./store";

@element
export class DfReviewFeed extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private placement = useSelector(
        this,
        store.select(({ placement }) => placement),
    );

    override render() {
        const { board_name, name, part_name, nozzle, feed_result } = this.placement.get();

        const fedPart = feed_result?.value ?? null;
        const error = feed_result?.error ?? null;

        const isFailed = !!error;

        const statusPart = isFailed
            ? html`<gl-host-error .error=${error}></gl-host-error>`
            : html`<gl-message variant="success">
                  Fed <code>${fedPart?.part_name}</code> from <code>${fedPart?.feeder_name}</code>
              </gl-message>`;

        return html`<gl-panel title="Review feed" icon="measuring_tape">
            <gl-stack>
                <gl-field label="Status"> ${statusPart} </gl-field>
                <gl-field label="Board">
                    <gl-text-input readonly value="${board_name}"></gl-text-input>
                </gl-field>
                <gl-field label="Placement">
                    <gl-text-input readonly value="${name}"></gl-text-input>
                </gl-field>
                <gl-field label="Part">
                    <gl-text-input readonly value="${part_name}"></gl-text-input>
                </gl-field>
                <gl-field label="Nozzle">
                    <gl-text-input readonly value="${nozzle}"></gl-text-input>
                </gl-field>
                <gl-field label="Feeder">
                    <gl-text-input readonly value="${feed_result?.value?.feeder_name ?? ""}"></gl-text-input>
                </gl-field>
            </gl-stack>
            <gl-stack
                horizontal
                slot="footer"
                justify-content="space-between"
                @--button-click=${this._handleActionClick}>
                <gl-button-group>
                    <gl-button name="cancel_placement" variant="danger" quiet>Cancel placement</gl-button>
                </gl-button-group>
                <gl-button-group align="right">
                    <gl-button name="retry_feed">Retry feed</gl-button>
                    <gl-button name="continue" variant="success" ?disabled=${isFailed}>Continue</gl-button>
                </gl-button-group>
            </gl-stack>
        </gl-panel>`;
    }

    private async _handleActionClick({ source: { name } }: ButtonClickEvent) {
        switch (name) {
            case "cancel_placement":
                return await store.get().cancelPlacement();
            case "retry_feed":
                return await store.get().retryFeed();
            case "continue":
                return await store.get().resume();
        }
    }
}
