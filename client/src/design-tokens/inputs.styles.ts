/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host,
    :root {
        --error-color: var(--color-rose-500);
        --disabled-fg: var(--color-zinc-600);
        --disabled-bg: var(--color-zinc-100);
        --focus-color: var(--color-violet-600);
        --focus-outline: 1px solid var(--focus-color);
        --kbd-focus-color: var(--color-cyan-600);
        --kbd-focus-outline: 1px solid var(--kbd-focus-color);
        --error-outline: 1px solid var(--error-color);
        --quiet-bg: var(--color-zinc-400);

        /*
        <gl-text-input> & friends
        */
        --input-height: var(--size-36);
        --input-padding: var(--spacing-2) var(--spacing-2);
        --input-internal-spacing: var(--spacing-3);

        --input-fg: var(--fg);
        --input-bg: var(--color-zinc-200);
        --input-placeholder-fg: var(--color-gray-600);
        --input-disabled-fg: var(--disabled-fg);
        --input-disabled-bg: var(--disabled-bg);
        --input-quiet-bg: var(--quiet-bg);

        --field-spacing: var(--spacing-2);
        --field-internal-spacing: var(--spacing-5);
        --field-label-fg: var(--fg);
        --field-caption-fg: var(--color-secondary-600);
        --field-caption-size: var(--font-size-s);
        --field-validation-fg: var(--color-rose-600);
    }
`;
