/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isArray } from "@glimmer/common/types";
import { useSelector } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/components/host-error";
import type { ButtonClickEvent } from "@glimmer/elements";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, live } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import { emptyDetectionOptions } from "../common/placement-summary";
import "../components/flight-layout";

import styles from "./review-align.styles";
import { store } from "./store";

@element
export class DfReviewAlign extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private placement = useSelector(
        this,
        store.select(({ placement }) => placement),
    );
    private jogger = useSelector(
        this,
        store.select(({ jogger }) => jogger),
    );
    private detectionOptions = useSelector(
        this,
        store.select(({ detection_options }) => detection_options),
    );
    private didAdjust = useSelector(
        this,
        store.select(({ did_adjust_alignment, did_adjust_detection_options }) => ({
            alignment: did_adjust_alignment,
            detectionOptions: did_adjust_detection_options,
        })),
    );

    override render() {
        const jogger = this.jogger.get();
        const detectionOptions = this.detectionOptions.get();
        const didAdjust = this.didAdjust.get();
        const {
            board_name,
            name,
            part_name,
            nozzle,
            rotation_in_tape,
            align_result,
            world_xyr: [[_xy], targetRotation],
        } = this.placement.get();

        const alignMethod = align_result?.value?.method ?? "error";
        const error = align_result?.error ?? null;
        const didSucceed = !error;
        const size = isArray(detectionOptions.size) ? Math.max(...detectionOptions.size) : detectionOptions.size;

        const showVision = (!didSucceed || alignMethod == "visual") && !didAdjust.alignment;

        const badgesPart = [
            didAdjust.detectionOptions ? html`<gl-badge> <gl-icon>info</gl-icon> Options modified </gl-badge>` : null,
            didAdjust.alignment
                ? html`<gl-badge variant="primary"> <gl-icon>joystick</gl-icon> Alignment modified </gl-badge>`
                : null,
            !didAdjust.alignment
                ? didSucceed
                    ? html`<gl-badge variant="success"> <gl-icon>check</gl-icon> Will be placed </gl-badge>`
                    : html`<gl-badge variant="danger"> <gl-icon>warning</gl-icon> Will be cancelled</gl-badge>`
                : null,
        ];

        const statusPart = didAdjust.alignment
            ? html`<gl-message variant="primary">Alignment modified</gl-message>`
            : didSucceed
              ? html`<gl-message variant="success">
                    ${alignMethod == "visual" ? "Visually aligned" : "Manually aligned"}
                </gl-message>`
              : html`<gl-host-error .error=${error}></gl-host-error>`;

        const continueButtonsPart = didAdjust.alignment
            ? html`<gl-button name="confirm" icon="grid_guides" variant="success"> Confirm </gl-button>`
            : html`<gl-button name="resume" icon="resume" variant="success"> Resume </gl-button>
                  <gl-button name="step" trailing-icon="step" variant="accent"> Step </gl-button>`;

        return html`
            <df-flight-layout>
                <df-camera-preview
                    slot="camera"
                    show-bottom
                    show-vision
                    selected=${showVision ? "vision" : "bottom"}
                    show-crosshair>
                </df-camera-preview>

                <gl-panel slot="sidebar" title="Review align" icon="grid_guides">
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
                            <gl-text-input
                                readonly
                                value=${Formatters.degrees(rotation_in_tape)}
                                suffix="°"></gl-text-input>
                        </gl-field>
                        <gl-field label="Target rotation">
                            <gl-text-input
                                readonly
                                value="${Formatters.degrees(targetRotation)}"
                                suffix="°"></gl-text-input>
                        </gl-field>
                    </gl-stack>
                </gl-panel>

                <gl-panel slot="sidebar" title="Detection options" icon="search">
                    <form @change=${this._handleDetectionOptionsChange} @submit=${(e: Event) => e.preventDefault()}>
                        <gl-stack>
                            <gl-field label="Light sensitivity">
                                <gl-slider
                                    name="light_sensitivity"
                                    min="0"
                                    max="2"
                                    value="${live(detectionOptions.light_sensitivity.toFixed(2))}"
                                    step="0.01"></gl-slider>
                            </gl-field>
                            <gl-field label="Size">
                                <gl-text-input
                                    name="size"
                                    type="number"
                                    min="0"
                                    max="100"
                                    step="0.01"
                                    suffix="mm"
                                    value="${live(size.toFixed(2))}"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </form>
                </gl-panel>

                <df-jogger-xyr
                    slot="sidebar"
                    .jogger=${jogger}
                    .adjustPosition=${store.get().adjustAlignment}></df-jogger-xyr>

                <gl-button slot="left" name="skip" variant="danger" quiet @--button-click=${this._handleActionClick}>
                    Skip
                </gl-button>
                <gl-button slot="left" name="retry_feed" @--button-click=${this._handleActionClick}>
                    Retry feed
                </gl-button>
                <gl-button slot="left" name="retry_pick" @--button-click=${this._handleActionClick}>
                    Retry pick
                </gl-button>
                <gl-button slot="left" name="retry_align" @--button-click=${this._handleActionClick}>
                    Retry align
                </gl-button>
                <gl-button-group
                    slot="right"
                    part="continue-buttons"
                    align="right"
                    @--button-click=${this._handleActionClick}>
                    <gl-stack part="badges" horizontal spacing="3"> ${badgesPart} </gl-stack>
                    ${continueButtonsPart}
                </gl-button-group>
            </df-flight-layout>
        `;
    }

    private async _handleActionClick({ source: { name } }: ButtonClickEvent) {
        switch (name) {
            case "skip":
                return await store.get().cancelPlacement();
            case "retry_feed":
                return await store.get().retryFeedAndPick();
            case "retry_pick":
                return await store.get().retryPick();
            case "retry_align":
                return await store.get().retryAlign();
            case "confirm":
                return await store.get().confirmAlignment();
            case "resume":
                return await store.get().resume();
            case "step":
                return await store.get().stepOut();
        }
    }

    private async _handleDetectionOptionsChange(e: Event) {
        const form = (e.target as HTMLElement).closest("form");
        if (!form || !form.reportValidity) {
            return;
        }
        const formData = getFormData(form, { convertNumbers: true });
        const options = { ...emptyDetectionOptions(), ...formData };

        console.log({ options });
        await store.get().adjustDetectionOptions(options);
    }
}
