/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Task } from "@lit/task";

import { humanize } from "@glimmer/common/string";
import "@glimmer/dogfood/components/host-error";
import { GlimmerElement } from "@glimmer/elements";
import { attribute, element, html } from "@glimmer/lit";

import { DetailsListBuilder, styles as detailsListStyles } from "../components/detail-list-builder";
import { resolveImageUrl } from "../stores/images";
import styles from "./placement-details.styles";
import { actions, store } from "./store";

@element
export class DfPlacementDetails extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, detailsListStyles, styles];

    @attribute()
    boardName: string | null = null;

    @attribute()
    placementName: string | null = null;

    private _placementTask = new Task(this, {
        task: async ([boardName, placementName]) => {
            if (!boardName || !placementName) {
                return null;
            }

            return await actions.getPlacement(boardName, placementName);
        },
        args: () => [this.boardName, this.placementName] as const,
    });

    override connectedCallback() {
        super.connectedCallback();

        // TODO: HACK: This is done to refresh the placement info whenever the host flight state changes, but it's a
        // bit of a hack because it refreshes the entire placement details whenever *any* flight state changes.
        // This is done because placement details can change on the host and this details screen should update as the
        // placement changes, but we don't currently have a way to listen for changes to a specific placement.
        this.disposables.add({
            dispose: store.subscribe(async () => {
                await this._placementTask.run();
            }),
        });
    }

    override render() {
        const { boardName, placementName } = this;

        if (!boardName || !placementName) {
            return html`<p>No placement selected.</p>`;
        }

        return this._placementTask.render({
            pending: () => html`<p>Loading placement details...</p>`,
            error: (error) => html`<gl-host-error .error=${error}></gl-host-error>`,
            complete: (p) => {
                if (!p) {
                    return html`<p>No placement selected</p>`;
                }

                const {
                    destination_pose,
                    target_part_pose,
                    aligned_part,
                    align_result,
                    machine_align_result,
                    pick_result,
                    feed_result,
                    feed_info,
                    picked_part,
                } = p;
                const machineAlignValue = machine_align_result?.value;
                const machineAlignError = machine_align_result?.error;
                const pickValue = pick_result?.value;
                const pickError = pick_result?.error;
                const feedValue = feed_result?.value;
                const feedError = feed_result?.error;

                const wasAlignedByOperator = aligned_part?.by === "operator";

                const succeededBadge = html`<gl-badge variant="success">Succeeded</gl-badge>`;
                const failedBadge = html`<gl-badge variant="danger">Failed</gl-badge>`;
                const notStartedBadge = html`<gl-badge variant="secondary">Not started</gl-badge>`;
                const operatorOverrideBadge = html`<gl-badge variant="primary">Overriden by operator</gl-badge>`;

                const feedBadge = feedValue ? succeededBadge : feedError ? failedBadge : notStartedBadge;
                const pickBadge = pickValue ? succeededBadge : pickError ? failedBadge : notStartedBadge;
                const alignBadge = aligned_part ? succeededBadge : align_result?.error ? failedBadge : notStartedBadge;
                const machineAlignBadge = machineAlignValue
                    ? succeededBadge
                    : machineAlignError
                      ? failedBadge
                      : notStartedBadge;

                // TODO: This should eventually be available without fed part
                const fullFeederName = feed_info
                    ? `${feed_info.feeder_type} / ${feed_info.feeder_name}`
                    : p.feeder_name;

                const machineAlignImageUrl = resolveImageUrl(
                    machineAlignValue?.image_url ?? machineAlignError?.image_url,
                );

                const dl = new DetailsListBuilder();

                return dl.list(
                    dl.section("Overview"),
                    dl.field("Board", dl.text(p.board_name)),
                    dl.field("Placement", dl.text(p.name)),
                    dl.field("State", dl.text(humanize(p.state))),
                    p.outcome && dl.field("Outcome", dl.text(humanize(p.outcome))),
                    p.failed_reason && dl.field("Failed reason", dl.text(humanize(p.failed_reason))),
                    p.takeover_state && dl.field("Takeover state", dl.text(humanize(p.takeover_state))),
                    p.takeover_reason && dl.field("Takeover reason", dl.text(humanize(p.takeover_reason))),
                    dl.field("Discarded", dl.text(p.discard_count, { suffix: "times" })),
                    dl.section("Part"),
                    dl.field("Name", dl.text(p.part.name)),
                    dl.field("Nozzle", dl.text(humanize(p.part.nozzle))),
                    dl.field("Thickness", dl.mm(p.part.thickness)),
                    dl.field("Rotation in tape", dl.degrees(p.part.rotation_in_tape)),
                    dl.section("Feed", feedBadge),
                    dl.field("Feed attempts", dl.text(p.feed_count)),
                    fullFeederName && dl.field("Feeder", dl.text(fullFeederName)),
                    feedError && dl.field("Error", dl.error(feedError)),
                    feed_info && dl.field("Pick position", dl.xyz(feed_info.pick_position)),
                    feed_info && dl.field("Initial rotation", dl.degrees(feed_info.initial_rotation)),
                    dl.section("Pick", pickBadge),
                    dl.field("Pick attempts", dl.text(p.pick_count)),
                    p.pick_position && dl.field("Pick position", dl.xyz(p.pick_position)),
                    pickError && dl.field("Error", dl.error(pickError)),
                    picked_part && dl.field("Picked by", dl.text(humanize(picked_part.by))),
                    dl.section("Align", alignBadge),
                    aligned_part && dl.field("Aligned by", dl.text(humanize(aligned_part.by))),
                    aligned_part && dl.field("Nozzle rotation", dl.degrees(aligned_part.pose.nozzle_rotation)),
                    aligned_part && dl.field("Nozzle position", dl.xyz(aligned_part.pose.nozzle_position)),
                    aligned_part && dl.field("Offset from camera", dl.xyz(aligned_part.pose.offset_from_reference)),
                    aligned_part && dl.field("Offset from head", dl.xy(aligned_part.pose.offset_from_head)),
                    target_part_pose && dl.field("Initial rotation", dl.degrees(target_part_pose.initial_rotation)),
                    target_part_pose &&
                        dl.field("Destination rotation", dl.degrees(target_part_pose.destination_rotation)),
                    target_part_pose &&
                        dl.field("Estimated nozzle rotation", dl.degrees(target_part_pose.estimated_nozzle_rotation)),
                    dl.section("Machine align", wasAlignedByOperator ? operatorOverrideBadge : null, machineAlignBadge),
                    machineAlignImageUrl && html`<img src=${machineAlignImageUrl.href} alt="Align image" />`,
                    machineAlignError && dl.field("Error", dl.error(machineAlignError)),
                    dl.field("Machine align attempts", dl.text(p.machine_align_count)),
                    dl.field(
                        "Light sensitivity",
                        dl.text(p.detection_options.light_sensitivity * 100, { suffix: "%" }),
                    ),
                    dl.field("Diameter", dl.mm(p.detection_options.diameter)),
                    dl.section("Place"),
                    dl.field("Destination", dl.xyr(destination_pose.world_position, destination_pose.world_rotation)),
                    dl.field("Local", dl.xyr(destination_pose.local_position, destination_pose.local_rotation)),
                );
            },
        });
    }
}
