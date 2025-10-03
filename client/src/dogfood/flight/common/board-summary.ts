/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";

import type { PlacementSummary } from "./placement-summary";

export type BoardSummary = {
    state: "not_started" | "in_progress" | "completed" | "cancelled";
    name: string;
    world_xyr: [Vec2, number];
    placements: Record<string, PlacementSummary>;
};
