/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";

export type NozzleOptions = {
    light_sensitivity: number;
    diameter: number;
};

export type FiducialOptions = {
    light_sensitivity: number;
    diameter: number;
    margin: number;
};

export function emptyFiducialOptions(): FiducialOptions {
    return {
        light_sensitivity: 0.5,
        diameter: 1,
        margin: 0.25,
    };
}

/* See: host/src/glimmer/dogfood/app/preflight/measurement/rpc.py */

export type MeasureError = {
    message: string;
    error: ExceptionInfo | null;
    image_url: string | null;
};

export type Scalar = {
    value: number;
    image_url: string | null;
};

export type XY = {
    value: Vec2;
    image_url: string | null;
};

export type XYZ = {
    value: Vec3;
    image_url: string | null;
};

export type ScalarResult = Result<Scalar, MeasureError>;
export type XYResult = Result<XY, MeasureError>;
export type XYZResult = Result<XYZ, MeasureError>;
