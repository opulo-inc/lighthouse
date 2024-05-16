/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export const primitiveColorNames = [
    "gray",
    "red",
    "orange",
    "amber",
    "yellow",
    "lime",
    "green",
    "emerald",
    "teal",
    "cyan",
    "sky",
    "blue",
    "indigo",
    "violet",
    "purple",
    "fuchsia",
    "pink",
    "rose",
] as const;
export type PrimitiveColorName = (typeof primitiveColorNames)[number];

export const primitiveColorShades = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950] as const;
export type PrimitiveColorShade = (typeof primitiveColorShades)[number];
