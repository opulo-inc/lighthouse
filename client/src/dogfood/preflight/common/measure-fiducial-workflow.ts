/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";

export type Fiducial = {
    name: string;
    position: Vec2;
    options: FiducialMeasureOptions;
};

export type FiducialMeasureOptions = {
    light_sensitivity: number;
    diameter: number;
};

export type FiducialMeasurement = {
    position: Vec2;
    image: string | null;
};

export type FiducialMeasureError = {
    message: string;
    image: string | null;
    error: ExceptionInfo | null;
};

export type FiducialMeasureResult = Result<FiducialMeasurement, FiducialMeasureError>;

export const emptyFiducial = (): Fiducial => ({
    name: "",
    position: [0, 0],
    options: emptyFiducialMeasureOptions(),
});

export const emptyFiducialMeasureOptions = (): FiducialMeasureOptions => ({
    light_sensitivity: 0,
    diameter: 0,
});
