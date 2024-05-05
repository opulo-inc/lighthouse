/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export type Spacing = "none" | "3xs" | "2xs" | "xs" | "s" | "m" | "l" | "xl" | "2xl" | "3xl" | "4xl" | "";

export const spacingStyles = css`
    :host([spacing="none"]) {
        --spacing: 0;
    }
    :host([spacing="3xs"]) {
        --spacing: var(--sl-spacing-3x-small);
    }
    :host([spacing="2xs"]) {
        --spacing: var(--sl-spacing-2x-small);
    }
    :host([spacing="xs"]) {
        --spacing: var(--sl-spacing-x-small);
    }
    :host([spacing="s"]) {
        --spacing: var(--sl-spacing-small);
    }
    :host([spacing="m"]) {
        --spacing: var(--sl-spacing-medium);
    }
    :host([spacing="l"]) {
        --spacing: var(--sl-spacing-large);
    }
    :host([spacing="xl"]) {
        --spacing: var(--sl-spacing-x-large);
    }
    :host([spacing="2xl"]) {
        --spacing: var(--sl-spacing-2x-large);
    }
    :host([spacing="3xl"]) {
        --spacing: var(--sl-spacing-3x-large);
    }
    :host([spacing="4xl"]) {
        --spacing: var(--sl-spacing-4x-large);
    }
`;
