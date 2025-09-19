/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";

export type MeasureNozzleXYOptions = {
    light_sensitivity: number;
    diameter: number;
};

export type NozzleXY = {
    name: string;
    position: Vec2;
    reference_position: Vec2;
    options: MeasureNozzleXYOptions;
};

export type PendingNozzleXY = {
    initial: NozzleXY;
    position: Vec2;
    options: MeasureNozzleXYOptions;
};

export type ConfirmedNozzleXY = {
    initial: NozzleXY;
    position: Vec2;
    options: MeasureNozzleXYOptions;
};

export type NozzleXYZ = {
    name: string;
    position: Vec3;
    reference_position: Vec3;
};

export type PendingNozzleXYZ = {
    initial: NozzleXYZ;
    position: Vec3;
};

export type ConfirmedNozzleXYZ = {
    initial: NozzleXYZ;
    position: Vec3;
};

export const emptyMeasureNozzleXYOptions = (): MeasureNozzleXYOptions => ({
    light_sensitivity: 0.5,
    diameter: 1,
});

export const emptyNozzleXY = (): NozzleXY => ({
    name: "",
    position: [0, 0],
    reference_position: [0, 0],
    options: emptyMeasureNozzleXYOptions(),
});

export const emptyPendingNozzleXY = (initial?: NozzleXY): PendingNozzleXY => ({
    initial: initial ?? emptyNozzleXY(),
    position: [0, 0],
    options: initial?.options ?? emptyMeasureNozzleXYOptions(),
});

export const emptyNozzleXYZ = (): NozzleXYZ => ({
    name: "",
    position: [0, 0, 0],
    reference_position: [0, 0, 0],
});

export const emptyPendingNozzleXYZ = (initial?: NozzleXYZ): PendingNozzleXYZ => ({
    initial: initial ?? emptyNozzleXYZ(),
    position: [0, 0, 0],
});
