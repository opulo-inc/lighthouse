/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export const semanticColorNames = ["primary", "secondary", "accent", "danger", "success", "ghost"] as const;
export type SemanticColorName = (typeof semanticColorNames)[number];

export const spacingValues = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"] as const;
export type SpacingValue = (typeof spacingValues)[number];
