/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";

export type NozzleXY = {
    name: string;
    position: Vec2;
    reference_position: Vec2;
    options: NozzleXYMeasureOptions;
};

export type NozzleXYMeasureOptions = {
    light_sensitivity: number;
    diameter: number;
};

export type NozzleXYMeasurement = {
    position: Vec2;
    image: string | null;
};

export type NozzleXYMeasureError = {
    message: string;
    image: string | null;
    error: ExceptionInfo | null;
};

export type NozzleXYMeasureResult = Result<NozzleXYMeasurement, NozzleXYMeasureError>;

export type NozzleXYZ = {
    name: string;
    position: Vec3;
    reference_position: Vec3;
};

export const emptyNozzleXY = (): NozzleXY => ({
    name: "",
    position: [0, 0],
    reference_position: [0, 0],
    options: { light_sensitivity: 0, diameter: 0 },
});

export const emptyNozzleXYZ = (): NozzleXYZ => ({
    name: "",
    position: [0, 0, 0],
    reference_position: [0, 0, 0],
});
