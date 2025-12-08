/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";

/* See: host/src/glimmer/dogfood/app/preflight/common/measurement_schema.py */

export type MeasureError = {
    message: string;
    image: string | null;
    error: ExceptionInfo | null;
};

export type Measurement<V> = {
    value: V;
    image: string | null;
};

export type ScalarMeasurement = Measurement<number>;
export type ScalarMeasurementResult = Result<ScalarMeasurement, MeasureError>;
export type XYMeasurement = Measurement<Vec2>;
export type XYMeasurementResult = Result<XYMeasurement, MeasureError>;
export type XYZMeasurement = Measurement<Vec3>;
export type XYZMeasurementResult = Result<XYZMeasurement, MeasureError>;
