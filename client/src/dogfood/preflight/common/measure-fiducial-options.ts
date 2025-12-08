/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/* See host/src/glimmer/dogfood/app/preflight/common/measure_fiducial_options.py */

export type MeasureFiducialOptions = {
    light_sensitivity: number;
    diameter: number;
    margin: number;
};

export function emptyMeasureFiducialOptions(): MeasureFiducialOptions {
    return {
        light_sensitivity: 0.5,
        diameter: 1,
        margin: 0.25,
    };
}
