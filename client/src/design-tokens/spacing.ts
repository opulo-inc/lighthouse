/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export const spacingValues = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"] as const;
export type SpacingValue = (typeof spacingValues)[number];
export type Spacing = "" | "none" | "s" | "m" | "l" | SpacingValue;

export const spacingStyles = css`
    :host() {
        --spacing: unset;
    }
    :host([spacing="none"]),
    :host([spacing="0"]) {
        --spacing: var(--spacing-0);
    }
    :host([spacing="1"]) {
        --spacing: var(--spacing-1);
    }
    :host([spacing="2"]) {
        --spacing: var(--spacing-2);
    }
    :host([spacing="3"]),
    :host([spacing="s"]) {
        --spacing: var(--spacing-3);
    }
    :host([spacing="4"]) {
        --spacing: var(--spacing-4);
    }
    :host([spacing="5"]),
    :host([spacing="m"]) {
        --spacing: var(--spacing-5);
    }
    :host([spacing="6"]) {
        --spacing: var(--spacing-6);
    }
    :host([spacing="7"]),
    :host([spacing="l"]) {
        --spacing: var(--spacing-7);
    }
    :host([spacing="8"]) {
        --spacing: var(--spacing-8);
    }
    :host([spacing="9"]) {
        --spacing: var(--spacing-9);
    }
    :host([spacing="10"]) {
        --spacing: var(--spacing-10);
    }
`;
