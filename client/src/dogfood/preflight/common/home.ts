/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import { emptyMeasureFiducialOptions, type MeasureFiducialOptions } from "./fiducials";

export type { MeasureFiducialOptions };

export type VisualHome = {
    position: Vec2;
    options: MeasureFiducialOptions;
};

export type PendingVisualHome = {
    initial: VisualHome;
    position: Vec2;
    options: MeasureFiducialOptions;
};

export type ConfirmedVisualHome = {
    initial: VisualHome;
    position: Vec2;
    options: MeasureFiducialOptions;
};

export const emptyVisualHome = (): VisualHome => ({
    position: [0, 0],
    options: emptyMeasureFiducialOptions(),
});

export const emptyPendingVisualHome = (initial?: VisualHome): PendingVisualHome => ({
    initial: initial ?? emptyVisualHome(),
    position: [0, 0],
    options: emptyMeasureFiducialOptions(),
});
