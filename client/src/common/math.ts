/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export function radians(degrees: number): number {
    return degrees * (Math.PI / 180);
}

export function degrees(radians: number): number {
    return radians / (Math.PI / 180);
}
