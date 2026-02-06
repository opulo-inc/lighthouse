/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/dogfood/components/host-error";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, live, nothing } from "@glimmer/lit";

import { watch } from "@glimmer/common/yrsa";
import { getFormData } from "@glimmer/lit/forms";
import "../preflight/components/camera-preview";
import type { XYR } from "../preflight/components/jogger";
import "../preflight/components/step-layout";
import styles from "./operator-align.styles";
import type { DetectionOptions, Placement } from "./schema";
import { actions, selectors } from "./store";

@element
export class DfOperatorAlign extends GlimmerElement {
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
                align_result,
                aligned_part,
                align_count,
                detection_options,
                world_rotation,
                adjusted_aligned_part,
            },
        } = this;

        if (!aligned_part) {
            return nothing;
        }

        const wasAdjusted = !!adjusted_aligned_part;
        const imageUrl = align_result?.value?.image_url;
        const error = align_result?.error ?? null;

        const [x, y, _] = aligned_part.position;
        const r = aligned_part.rotation;

        return html`<df-step-layout title="Operator align">
            <df-camera-preview
                slot="camera"
                show-bottom
                show-vision
                vision-image-url=${imageUrl ?? ""}
                selected="${wasAdjusted ? "bottom" : "vision"}"></df-camera-preview>

            <gl-stack slot="bottom" part="controls" horizontal justify-content="center">
                <gl-panel title="Placement details" icon="memory">
                    <gl-stack>
                        <gl-field label="Board">
                            <gl-text-input readonly value="${board_name}"></gl-text-input>
                        </gl-field>
                        <gl-field label="Placement">
                            <gl-text-input readonly value="${name}"></gl-text-input>
                        </gl-field>
                    </gl-stack>
                </gl-panel>
                <df-jogger-xyr .position=${[[x, y], r] as XYR} .adjustPosition=${this._adjustAlignment} title="Adjust">
                    <gl-stack slot="extras" spacing="3" class="long-buttons"></gl-stack>
                </df-jogger-xyr>
                <gl-panel title="Detection options" icon="search">
                    <form @change=${this._handleDetectionOptionsChange} @submit=${(e: Event) => e.preventDefault()}>
                        <gl-stack>
                            <gl-field label="Light sensitivity">
                                <gl-slider
                                    name="light_sensitivity"
                                    min="0"
                                    max="2"
                                    value="${live(detection_options.light_sensitivity.toFixed(2))}"
                                    step="0.01"></gl-slider>
                            </gl-field>
                            <gl-field label="Size">
                                <gl-text-input
                                    name="diameter"
                                    type="number"
                                    min="0"
                                    max="100"
                                    step="0.01"
                                    suffix="mm"
                                    value="${live(detection_options.diameter.toFixed(2))}"></gl-text-input>
                            </gl-field>
                        </gl-stack>
                    </form>
                </gl-panel>
            </gl-stack>

            <gl-stack slot="sidebar">
                <gl-panel part="actions" title="Actions" icon="prompt_suggestion">
                    <gl-stack spacing="3" class="long-buttons">
                        <gl-button variant="success" icon="check" @--button-click=${actions.confirmAligned}>
                            Confirm aligned
                        </gl-button>
                        <gl-button variant="danger" icon="block" @--button-click=${actions.abandonAlign}>
                            Abandon align
                        </gl-button>
                        <gl-button variant="accent" quiet icon="square_dot" @--button-click=${actions.retryAlign}>
                            Retry align
                        </gl-button>
                        <gl-button variant="accent" quiet icon="colorize" @--button-click=${actions.retryPick}>
                            Retry pick
                        </gl-button>
                        <gl-button variant="accent" quiet icon="cookie" @--button-click=${actions.retryFeed}>
                            Retry feed
                        </gl-button>
                    </gl-stack>
                </gl-panel>
                <gl-panel title="Alignment details" icon="square_dot">
                    ${wasAdjusted
                        ? html`<gl-badge slot="actions" variant="primary">Adjusted</gl-badge>`
                        : !error
                          ? html`<gl-badge slot="actions" variant="success">Success</gl-badge>`
                          : html`<gl-badge slot="actions" variant="danger">Failed</gl-badge>`}
                    <gl-stack>
                        ${!error
                            ? nothing
                            : html` <gl-host-error
                                  title=${error?.message ?? "unknown error"}
                                  .error=${error?.error}></gl-host-error>`}
                        <gl-field label="Target rotation">
                            <gl-text-input readonly value="${world_rotation}" suffix="°"></gl-text-input>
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
                        <gl-field label="Feeder">
                            <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                        </gl-field>
                        <gl-field label="Align attempts">
                            <gl-text-input readonly value="${align_count}"></gl-text-input>
                        </gl-field>
                    </gl-stack>
                </gl-panel>
            </gl-stack>
        </df-step-layout>`;
    }

    private async _handleDetectionOptionsChange(e: Event) {
        const form = (e.target as HTMLElement).closest("form");
        if (!form || !form.reportValidity) {
            return;
        }
        const formData = getFormData(form, { convertNumbers: true });
        const options: DetectionOptions = { ...this._placement.detection_options, ...formData };

        console.log({ options });

        await actions.adjustDetectionOptions(options);
    }

    private async _adjustAlignment([position, rotation]: [[number, number], number]) {
        return await actions.adjustAlignment(position, rotation);
    }
}
