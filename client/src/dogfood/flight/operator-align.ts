/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/components/cameras";
import "@glimmer/dogfood/components/host-error";
import type { XYR } from "@glimmer/dogfood/wizards/components/jogger";
import "@glimmer/dogfood/wizards/components/step-layout";
import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, live, nothing } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";

import styles from "./operator-align.styles";
import type { DetectionOptions, Placement } from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class DfOperatorAlign extends GlimmerElement {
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
                part: { name: partName, nozzle },
                feeder_name,
                machine_align_result,
                machine_align_count,
                destination_pose: { world_rotation },
                part_pose,
                adjusted_part_pose,
                detection_options,
                adjusted_detection_options,
                aligned_part,
                feed_info,
            },
        } = this;

        const wasAdjusted = !!adjusted_part_pose || !!adjusted_detection_options;
        const wasPoseAdjusted = !!adjusted_part_pose;
        const wasAlignedByOperator = aligned_part?.by === "operator";
        const error = machine_align_result?.error ?? null;

        const [x, y, _] = part_pose?.offset_from_reference ?? [0, 0, 0];
        const r = part_pose?.nozzle_rotation ?? 0;

        const isAligning = state === "aligning";
        const isSuccess = state === "aligned";
        const isFailed = state === "align_failed";
        const isDone = isSuccess || isFailed;

        const showVision = !wasPoseAdjusted && !wasAlignedByOperator;

        return html`<df-step-layout label="Operator align">
            <df-cameras
                slot="camera"
                show-bottom
                show-vision
                .visionResult=${machine_align_result}
                selected="${showVision ? "vision" : "bottom"}"></df-cameras>

            <gl-stack slot="bottom" part="controls" horizontal justify-content="center">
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
                <df-jogger-dxyr .position=${[[x, y], r] as XYR} .adjustPosition=${this._adjustPartPose} label="Adjust">
                    <gl-stack slot="extras" spacing="3" class="long-buttons"></gl-stack>
                </df-jogger-dxyr>
                <gl-panel label="Detection options" icon="search">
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
                <gl-panel part="actions" label="Actions" icon="prompt_suggestion">
                    <gl-badge slot="actions" variant="accent" ?hidden=${!isAligning}>Aligning</gl-badge>
                    <gl-icon slot="actions" spin ?hidden=${!isBusy}></gl-icon>
                    <gl-stack spacing="3" class="long-buttons">
                        <gl-button
                            variant="success"
                            icon="check"
                            ?disabled=${isBusy}
                            @--button-click=${actions.confirmAligned}>
                            Confirm aligned
                        </gl-button>
                        <gl-button
                            variant="danger"
                            icon="block"
                            ?disabled=${isBusy}
                            @--button-click=${actions.abandonAlign}>
                            Abandon align
                        </gl-button>
                        <gl-button
                            variant="accent"
                            quiet
                            icon="square_dot"
                            ?disabled=${isBusy}
                            @--button-click=${actions.retryAlign}>
                            Retry align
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
                <gl-panel label="Alignment details" icon="square_dot">
                    <gl-badge slot="actions" variant="success" ?hidden=${!isSuccess}>Success</gl-badge>
                    <gl-badge slot="actions" variant="danger" ?hidden=${!isFailed}>Failed</gl-badge>
                    <gl-badge slot="actions" variant="secondary" ?hidden=${isDone}>
                        <gl-icon spin></gl-icon> Pending
                    </gl-badge>
                    <gl-badge slot="actions" variant="primary" ?hidden=${!wasAdjusted || !isDone}> Adjusted </gl-badge>
                    <gl-badge slot="actions" variant="primary" ?hidden=${!wasAlignedByOperator || !isDone}>
                        Aligned by operator
                    </gl-badge>
                    <gl-stack>
                        ${!error
                            ? nothing
                            : html` <gl-host-error
                                  .label=${error?.message ?? "unknown error"}
                                  .error=${error?.error}></gl-host-error>`}
                        <gl-field label="Target rotation">
                            <gl-text-input
                                readonly
                                value="${Formatters.degrees(world_rotation)}"
                                suffix="°"></gl-text-input>
                        </gl-field>
                        <gl-field label="Initial part rotation">
                            <gl-text-input
                                readonly
                                value=${Formatters.degrees(feed_info?.initial_rotation ?? 0)}
                                suffix="°"></gl-text-input>
                        </gl-field>
                        <gl-field label="Part">
                            <gl-text-input readonly value="${partName}"></gl-text-input>
                        </gl-field>
                        <gl-field label="Nozzle">
                            <gl-text-input readonly value="${nozzle}"></gl-text-input>
                        </gl-field>
                        <gl-field label="Feeder">
                            <gl-text-input readonly value="${feeder_name ?? ""}"></gl-text-input>
                        </gl-field>
                        <gl-field label="Align attempts">
                            <gl-text-input readonly value="${machine_align_count}"></gl-text-input>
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

        await actions.adjustDetectionOptions(options);
    }

    private async _adjustPartPose([position, rotation]: XYR) {
        return await actions.adjustPartPose(position, rotation);
    }
}
