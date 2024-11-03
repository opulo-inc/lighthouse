/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host,
    :root {
        --gl-error-color: var(--color-rose-500);
        --gl-disabled-fg: var(--color-zinc-600);
        --gl-disabled-bg: var(--color-black);
        --gl-focus-color: var(--color-violet-600);
        --gl-focus-outline: 1px solid var(--gl-focus-color);
        --gl-kbd-focus-color: var(--color-cyan-600);
        --gl-kbd-focus-outline: 1px solid var(--gl-kbd-focus-color);
        --gl-error-outline: 1px solid var(--gl-error-color);

        /*
        <gl-text-input> & friends
        */
        --gl-input-height: 2.25rem;
        --gl-input-padding: var(--gl-spacing-2) var(--gl-spacing-2);
        --gl-input-internal-spacing: var(--gl-spacing-3);

        --gl-input-fg: var(--gl-fg);
        --gl-input-bg: var(--color-zinc-200);
        --gl-input-placeholder-fg: var(--color-gray-600);
        --gl-input-disabled-fg: var(--gl-disabled-fg);
        --gl-input-disabled-bg: var(--gl-disabled-bg);

        --gl-field-spacing: var(--gl-spacing-2);
        --gl-field-internal-spacing: var(--gl-spacing-5);
        --gl-field-label-fg: var(--gl-fg);
        --gl-field-caption-fg: var(--color-secondary-600);
        --gl-field-caption-size: var(--gl-font-size-s);
        --gl-field-validation-fg: var(--color-rose-600);
    }
`;
