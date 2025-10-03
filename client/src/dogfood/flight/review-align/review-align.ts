/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import "@glimmer/dogfood/components/host-error";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, live } from "@glimmer/lit";

import { isArray } from "@glimmer/common/types";
import Formatters from "@glimmer/dogfood/common/formatters";
import type { ButtonClickEvent } from "@glimmer/elements";
import { getFormData } from "@glimmer/lit/forms";
import { emptyDetectionOptions } from "../common/placement-summary";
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

    override render() {
        const { board_name, name, part_name, nozzle, align_result, feeder_name, world_xyr } = this.placement.get();
        const jogger = this.jogger.get();
        const detectionOptions = this.detectionOptions.get();
        const targetRotation = world_xyr[1];

        const size = isArray(detectionOptions.size) ? Math.max(...detectionOptions.size) : detectionOptions.size;

        const alignedPart = align_result?.value ?? null;
        const error = align_result?.error ?? null;

        console.log({ alignedPart, error, jogger });

        const isFailed = !!error;

        const statusPart = isFailed
            ? html`<gl-host-error .error=${error}></gl-host-error>`
            : html`<gl-message variant="success"> Aligned </gl-message>`;

        return html`
            <gl-stack class="container" horizontal spacing="0">
                <gl-stack class="camera-preview-container" grow="1">
                    <df-camera-preview
                        show-bottom
                        show-vision
                        selected=${jogger.was_moved ? "bottom" : "vision"}
                        show-crosshair>
                    </df-camera-preview>
                </gl-stack>
                <gl-panel title="Review align" icon="grid_guides">
                    <form @change=${this._handleDetectionOptionsChange} @submit=${(e: Event) => e.preventDefault()}>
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
                                <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Target rotation">
                                <gl-text-input readonly value="${Formatters.angle(targetRotation)}"></gl-text-input>
                            </gl-field>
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
                                    suffix="mm"
                                    value="${live(size.toFixed(2))}"></gl-text-input>
                            </gl-field>
                            <gl-center>
                                <df-jogger-xyr
                                    .jogger=${jogger}
                                    .adjustPosition=${store.get().adjustAlignment}></df-jogger-xyr>
                            </gl-center>
                        </gl-stack>
                    </form>
                    <gl-stack slot="footer" @--button-click=${this._handleActionClick}>
                        <gl-stack horizontal justify-content="space-between">
                            <gl-button-group>
                                <gl-button name="retry_feed">Retry feed</gl-button>
                                <gl-button name="retry_pick">Retry pick</gl-button>
                                <gl-button name="retry_align">Retry align</gl-button>
                            </gl-button-group>
                            <gl-button-group align="right">
                                <gl-button name="save_and_continue" variant="accent" ?disabled=${!jogger.was_moved}>
                                    Save & continue
                                </gl-button>
                            </gl-button-group>
                        </gl-stack>
                        <gl-stack horizontal justify-content="space-between">
                            <gl-button name="cancel" variant="danger" quiet>Cancel</gl-button>
                            <gl-button name="continue" variant="success" ?disabled=${isFailed}>Continue</gl-button>
                        </gl-stack>
                    </gl-stack>
                </gl-panel>
            </gl-stack>
        `;
    }

    private async _handleActionClick({ source: { name } }: ButtonClickEvent) {
        switch (name) {
            case "cancel":
                return await store.get().cancelPlacement();
            case "retry_feed":
                return await store.get().retryFeedAndPick();
            case "retry_pick":
                return await store.get().retryPick();
            case "retry_align":
                return await store.get().retryAlign();
            case "save_and_continue":
                return await store.get().confirmAlignment();
            case "continue":
                return await store.get().resume();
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
