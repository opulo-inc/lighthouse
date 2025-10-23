/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import "@glimmer/dogfood/components/host-error";
import type { ButtonClickEvent } from "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html } from "@glimmer/lit";

import "../components/flight-layout";

import Formatters from "@glimmer/dogfood/common/formatters";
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
        const { board_name, name, part_name, nozzle, rotation_in_tape, feed_result, pick_xyz } = this.placement.get();

        const fedPart = feed_result?.value ?? null;
        const error = feed_result?.error ?? null;
        const [x, y, z] = pick_xyz ?? [null, null, null];
        const didSucceed = !error;

        const badgeParts = didSucceed
            ? html`<gl-badge variant="success"> <gl-icon>check</gl-icon> Will be placed </gl-badge>`
            : html`<gl-badge variant="danger"> <gl-icon>warning</gl-icon> Will be cancelled</gl-badge>`;

        const statusPart = didSucceed
            ? html`<gl-message variant="success">
                  Fed <code>${fedPart?.part_name}</code> from <code>${fedPart?.feeder_name}</code>
              </gl-message>`
            : html`<gl-host-error .error=${error}></gl-host-error>`;

        return html` <df-flight-layout>
            <gl-panel title="Review feed" icon="measuring_tape">
                <gl-stack>
                    <gl-field> ${statusPart} </gl-field>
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
                    <gl-field label="Rotation in tape">
                        <gl-text-input readonly value="${rotation_in_tape}"></gl-text-input>
                    </gl-field>
                    <gl-field label="Feeder">
                        <gl-text-input readonly value="${feed_result?.value?.feeder_name ?? ""}"></gl-text-input>
                    </gl-field>
                    <gl-field label="Pick location">
                        <label for="x">X</label>
                        <gl-text-input name="x" readonly value=${Formatters.mm(x)}></gl-text-input>
                        <label for="y">Y</label>
                        <gl-text-input name="y" readonly value=${Formatters.mm(y)}></gl-text-input>
                        <label for="z">Z</label>
                        <gl-text-input name="z" readonly value=${Formatters.mm(z)}></gl-text-input>
                    </gl-field>
                </gl-stack>
            </gl-panel>

            <gl-button slot="left" name="skip" variant="danger" quiet @--button-click=${this._handleActionClick}>
                Skip
            </gl-button>
            <gl-button slot="left" name="retry_feed" @--button-click=${this._handleActionClick}> Retry feed </gl-button>
            <gl-button-group
                slot="right"
                part="continue-buttons"
                align="right"
                @--button-click=${this._handleActionClick}>
                <gl-stack part="badges" horizontal spacing="3"> ${badgeParts} </gl-stack>
                <gl-button name="resume" icon="resume" variant="success"> Resume </gl-button>
                <gl-button name="step" trailing-icon="step" variant="accent"> Step </gl-button>
            </gl-button-group>
        </df-flight-layout>`;
    }

    private async _handleActionClick({ source: { name } }: ButtonClickEvent) {
        switch (name) {
            case "skip":
                return await store.get().cancelPlacement();
            case "retry_feed":
                return await store.get().retryFeed();
            case "resume":
                return await store.get().resume();
            case "step":
                return await store.get().stepOut();
        }
    }
}
