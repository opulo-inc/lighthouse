/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";

export type Phase = "feed" | "pick" | "align" | "place";

export type State = (typeof StateOrder)[number];

export const StateOrder = [
    "initial",
    "feeding",
    "fed",
    "feed_failed",
    "picking",
    "pick_failed",
    "picked",
    "aligning",
    "align_failed",
    "aligned",
    "placing",
    "placed",
    "place_failed",
    "discarding",
    "discarded",
    "cancelled",
] as const;

export const StateOrderInverse = Object.fromEntries(StateOrder.map((state, index) => [state, index])) as Record<
    State,
    number
>;

export type PlacementSummary = {
    state: State;
    name: string;
    board_name: string;
    part_name: string;
    nozzle: string;
    rotation_in_tape: number;
    board_xyr: [Vec2, number];
    world_xyr: [Vec2, number];

    feed_result: FeedResult | null;
    pick_xyz: Vec3 | null;
    feeder_name: string | null;

    align_result: AlignSummaryResult | null;
    detection_options: DetectionOptions | null;

    cancelled_reason: string | null;
    cancelled_from: State | null;
};

export const emptyPlacementSummary = (): PlacementSummary => ({
    state: "initial",
    name: "",
    board_name: "",
    part_name: "",
    nozzle: "",
    rotation_in_tape: 0,
    board_xyr: [[0, 0], 0],
    world_xyr: [[0, 0], 0],
    feed_result: null,
    pick_xyz: null,
    feeder_name: null,
    align_result: null,
    detection_options: null,
    cancelled_reason: null,
    cancelled_from: null,
});

export type FeedResult = Result<{
    feeder_name: string;
    part_name: string;
    pick_xyz: Vec3;
    nozzle: string;
}>;

export type AlignSummary =
    | {
          method: "visual";
          offset: Vec2;
          rotation: number;
          detection_options: DetectionOptions;
          image: string;
      }
    | {
          method: "manual";
          offset: Vec2;
          rotation: number;
      };

export type AlignErrorSummary = ExceptionInfo & {
    type: "AlignErrorSummary";
    args: string[];
    image: string | null;
    detection_options: DetectionOptions;
};

export type AlignSummaryResult = Result<AlignSummary, AlignErrorSummary>;

export const getAlignSummaryImage = (result: AlignSummaryResult | null | undefined): string | null => {
    if (!result) {
        return null;
    }
    if (result.value) {
        return result.value.method == "visual" ? result.value.image : null;
    }
    return result.error?.image ?? null;
};

export type DetectionOptions = {
    size: Vec2 | number;
    light_sensitivity: number;
};

export const emptyDetectionOptions = (): DetectionOptions => ({
    size: 0,
    light_sensitivity: 0,
});
