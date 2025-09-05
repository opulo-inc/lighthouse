/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export type Vec3 = [number, number, number];
export type Vec2 = [number, number];
export type Matrix3 = [number, number, number, number, number, number, number, number, number];
export type SpatialTransform = { forward: Matrix3; reverse: Matrix3 };

export const emptyMatrix: Readonly<Matrix3> = [0, 0, 0, 0, 0, 0, 0, 0, 0] as const;
export const identityMatrix: Readonly<Matrix3> = [1, 0, 0, 0, 1, 0, 0, 0, 1] as const;

export const emptySpatialTransform = (): SpatialTransform => ({
    forward: [...emptyMatrix],
    reverse: [...emptyMatrix],
});
export const identitySpatialTransform = (): SpatialTransform => ({
    forward: [...identityMatrix],
    reverse: [...identityMatrix],
});
