/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

type PaddingOne = "none" | "3xs" | "2xs" | "xs" | "s" | "m" | "l" | "xl" | "2xl" | "3xl" | "4xl" | "";
export type Padding = PaddingOne | `${PaddingOne} ${PaddingOne}`;

export const paddingStyles = css`
    :host([padding^="none "]) {
        --padding-inline: 0;
    }
    :host([padding^="3xs "]) {
        --padding-inline: var(--sl-spacing-3x-small);
    }
    :host([padding^="2xs "]) {
        --padding-inline: var(--sl-spacing-2x-small);
    }
    :host([padding^="xs "]) {
        --padding-inline: var(--sl-spacing-x-small);
    }
    :host([padding^="s "]) {
        --padding-inline: var(--sl-spacing-small);
    }
    :host([padding^="m "]) {
        --padding-inline: var(--sl-spacing-medium);
    }
    :host([padding^="l "]) {
        --padding-inline: var(--sl-spacing-large);
    }
    :host([padding^="xl "]) {
        --padding-inline: var(--sl-spacing-x-large);
    }
    :host([padding^="2xl "]) {
        --padding-inline: var(--sl-spacing-2x-large);
    }
    :host([padding^="3xl "]) {
        --padding-inline: var(--sl-spacing-3x-large);
    }
    :host([padding^="4xl "]) {
        --padding-inline: var(--sl-spacing-4x-large);
    }

    :host([padding$=" none"]) {
        --padding-block: 0;
    }
    :host([padding$=" 3xs"]) {
        --padding-block: var(--sl-spacing-3x-small);
    }
    :host([padding$=" 2xs"]) {
        --padding-block: var(--sl-spacing-2x-small);
    }
    :host([padding$=" xs"]) {
        --padding-block: var(--sl-spacing-x-small);
    }
    :host([padding$=" s"]) {
        --padding-block: var(--sl-spacing-small);
    }
    :host([padding$=" m"]) {
        --padding-block: var(--sl-spacing-medium);
    }
    :host([padding$=" l"]) {
        --padding-block: var(--sl-spacing-large);
    }
    :host([padding$=" xl"]) {
        --padding-block: var(--sl-spacing-x-large);
    }
    :host([padding$=" 2xl"]) {
        --padding-block: var(--sl-spacing-2x-large);
    }
    :host([padding$=" 3xl"]) {
        --padding-block: var(--sl-spacing-3x-large);
    }
    :host([padding$=" 4xl"]) {
        --padding-block: var(--sl-spacing-4x-large);
    }

    :host([padding="none"]) {
        --padding-inline: 0;
        --padding-block: 0;
    }
    :host([padding="3xs"]) {
        --padding-inline: var(--sl-spacing-3x-small);
        --padding-block: var(--sl-spacing-3x-small);
    }
    :host([padding="2xs"]) {
        --padding-inline: var(--sl-spacing-2x-small);
        --padding-block: var(--sl-spacing-2x-small);
    }
    :host([padding="xs"]) {
        --padding-inline: var(--sl-spacing-x-small);
        --padding-block: var(--sl-spacing-x-small);
    }
    :host([padding="s"]) {
        --padding-inline: var(--sl-spacing-small);
        --padding-block: var(--sl-spacing-small);
    }
    :host([padding="m"]) {
        --padding-inline: var(--sl-spacing-medium);
        --padding-block: var(--sl-spacing-medium);
    }
    :host([padding="l"]) {
        --padding-inline: var(--sl-spacing-large);
        --padding-block: var(--sl-spacing-large);
    }
    :host([padding="xl"]) {
        --padding-inline: var(--sl-spacing-x-large);
        --padding-block: var(--sl-spacing-x-large);
    }
    :host([padding="2xl"]) {
        --padding-inline: var(--sl-spacing-2x-large);
        --padding-block: var(--sl-spacing-2x-large);
    }
    :host([padding="3xl"]) {
        --padding-inline: var(--sl-spacing-3x-large);
        --padding-block: var(--sl-spacing-3x-large);
    }
    :host([padding="4xl"]) {
        --padding-inline: var(--sl-spacing-3x-large);
        --padding-block: var(--sl-spacing-3x-large);
    }
`;
