/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export const semanticColorNames = ["primary", "secondary", "accent", "danger", "success", "ghost"] as const;
export type SemanticColorName = (typeof semanticColorNames)[number];
