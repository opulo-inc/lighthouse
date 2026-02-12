/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { humanize } from "@glimmer/common/string";
import "@glimmer/dogfood/components/host-error";
import { GlimmerElement } from "@glimmer/elements";
import { dotProperty, element, html } from "@glimmer/lit";

import { DetailsListBuilder, styles as detailsListStyles } from "../components/detail-list-builder";
import { resolveImageUrl } from "../stores/images";
import styles from "./placement-details.styles";
import type { Placement } from "./schema";

@element
export class DfPlacementDetails extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, detailsListStyles, styles];

    @dotProperty()
    placement: Placement | null = null;

    override render() {
        const p = this.placement;
        if (!p) {
            return html`<p>No placement selected.</p>`;
        }

        const {
            align_result: alignResult,
            pick_result: pickResult,
            feed_result: feedResult,
            aligned_part: alignedPart,
            fed_part: fedPart,
            picked_part: pickedPart,
        } = p;
        const alignValue = alignResult?.value;
        const alignError = alignResult?.error;
        const pickValue = pickResult?.value;
        const pickError = pickResult?.error;
        const feedValue = feedResult?.value;
        const feedError = feedResult?.error;

        const succeededBadge = html`<gl-badge variant="success">Succeeded</gl-badge>`;
        const failedBadge = html`<gl-badge variant="danger">Failed</gl-badge>`;
        const notStartedBadge = html`<gl-badge variant="secondary">Not started</gl-badge>`;

        const feedBadge = feedValue ? succeededBadge : feedError ? failedBadge : notStartedBadge;
        const pickBadge = pickValue ? succeededBadge : pickError ? failedBadge : notStartedBadge;
        const alignBadge = alignValue ? succeededBadge : alignError ? failedBadge : notStartedBadge;

        // TODO: This should eventually be available without fed part
        const fullFeederName = fedPart ? `${fedPart.feeder_type} / ${fedPart.feeder_name}` : p.feeder_name;

        const alignImageUrl = resolveImageUrl(alignValue?.image_url ?? alignError?.image_url);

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
            dl.section("Feed", feedBadge),
            dl.field("Feed attempts", dl.text(p.feed_count)),
            dl.field("Part", dl.text(p.part)),
            dl.field("Nozzle", dl.text(humanize(p.nozzle))),
            dl.field("Rotation in tape", dl.degrees(p.rotation_in_tape)),
            fullFeederName && dl.field("Feeder", dl.text(fullFeederName)),
            feedError && dl.field("Error", dl.error(feedError)),
            dl.section("Pick", pickBadge),
            dl.field("Pick attempts", dl.text(p.pick_count)),
            p.pick_position && dl.field("Pick position", dl.xyz(p.pick_position)),
            pickError && dl.field("Error", dl.error(pickError)),
            pickedPart && dl.field("Picked by", dl.text(humanize(pickedPart.by))),
            dl.section("Align", alignBadge),
            alignImageUrl && html`<img src=${alignImageUrl.href} alt="Align image" />`,
            alignError && dl.field("Error", dl.error(alignError)),
            dl.field("Align attempts", dl.text(p.align_count)),
            alignedPart && dl.field("Aligned by", dl.text(humanize(alignedPart.by))),
            alignedPart && dl.field("Offset", dl.xyz(alignedPart.offset)),
            alignedPart && dl.field("Rotation", dl.degrees(alignedPart.rotation)),
            alignedPart && dl.field("Target rotation", dl.degrees(p.world_rotation)),
            dl.field("Light sensitivity", dl.text(p.detection_options.light_sensitivity * 100, { suffix: "%" })),
            dl.field("Diameter", dl.mm(p.detection_options.diameter)),
            dl.section("Place"),
            dl.field("World position", dl.xyr(p.world_position, p.world_rotation)),
        );
    }
}
