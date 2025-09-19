/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2 } from "@glimmer/dogfood/common/geometry";

export type Fiducial = {
    name: string;
    board_name: string;
    board_position: Vec2;
    position: Vec2;
    options: MeasureFiducialOptions;
};

export type PendingFiducial = {
    initial: Fiducial;
    position: Vec2;
    options: MeasureFiducialOptions;
};

export type ConfirmedFiducial = {
    initial: Fiducial;
    position: Vec2;
    options: MeasureFiducialOptions;
};

export type MeasureFiducialOptions = {
    light_sensitivity: number;
    diameter: number;
    margin: number;
};

export const emptyFiducial = (): Fiducial => ({
    name: "",
    board_name: "",
    position: [0, 0],
    board_position: [0, 0],
    options: emptyMeasureFiducialOptions(),
});

export const emptyPendingFiducial = (initial?: Fiducial): PendingFiducial => ({
    initial: initial ?? emptyFiducial(),
    position: [0, 0],
    options: initial?.options ?? emptyMeasureFiducialOptions(),
});

export const emptyConfirmedFiducial = (initial?: Fiducial): PendingFiducial => ({
    initial: initial ?? emptyFiducial(),
    position: [0, 0],
    options: initial?.options ?? emptyMeasureFiducialOptions(),
});

export const emptyMeasureFiducialOptions = (): MeasureFiducialOptions => ({
    light_sensitivity: 0.5,
    diameter: 1,
    margin: 0.25,
});
