/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";

export type Measurement = {
    position: Vec2;
    image: string | null;
};

export type MeasureError = {
    message: string;
    image: string | null;
    error: ExceptionInfo | null;
};

export type MeasureResult = Result<Measurement, MeasureError>;
