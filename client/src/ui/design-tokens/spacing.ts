/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export const spacingValues = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"] as const;
export type SpacingValue = (typeof spacingValues)[number];
export type Spacing = "" | "none" | "s" | "m" | "l" | SpacingValue;

export const spacingStyles = css`
    :host() {
        --spacing: unset;
    }
    :host([spacing="none"]),
    :host([spacing="0"]) {
        --spacing: var(--gl-spacing-0);
    }
    :host([spacing="1"]) {
        --spacing: var(--gl-spacing-1);
    }
    :host([spacing="2"]) {
        --spacing: var(--gl-spacing-2);
    }
    :host([spacing="3"]),
    :host([spacing="s"]) {
        --spacing: var(--gl-spacing-3);
    }
    :host([spacing="4"]) {
        --spacing: var(--gl-spacing-4);
    }
    :host([spacing="5"]),
    :host([spacing="m"]) {
        --spacing: var(--gl-spacing-5);
    }
    :host([spacing="6"]) {
        --spacing: var(--gl-spacing-6);
    }
    :host([spacing="7"]),
    :host([spacing="l"]) {
        --spacing: var(--gl-spacing-7);
    }
    :host([spacing="8"]) {
        --spacing: var(--gl-spacing-8);
    }
    :host([spacing="9"]) {
        --spacing: var(--gl-spacing-9);
    }
    :host([spacing="10"]) {
        --spacing: var(--gl-spacing-10);
    }
`;
