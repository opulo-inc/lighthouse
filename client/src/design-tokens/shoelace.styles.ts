/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host,
    :root {
        /*
            Overrides for Shoelace's design tokens.
            See: https://shoelace.style/tokens
        */
        --sl-font-sans: var(--gl-font-sans);
        --sl-font-serif: var(--gl-font-serif);
        --sl-font-mono: var(--gl-font-mono);
        --sl-font-size-small: var(--gl-font-size-s);
        --sl-font-size-medium: var(--gl-font-size-m);
        --sl-font-size-large: var(--gl-font-size-l);
        --sl-letter-spacing-normal: var(--gl-letter-spacing-m);

        /* Note: intentionally shifted */
        --sl-color-primary-50: var(--color-primary-50);
        --sl-color-primary-100: var(--color-primary-100);
        --sl-color-primary-200: var(--color-primary-200);
        --sl-color-primary-300: var(--color-primary-300);
        --sl-color-primary-400: var(--color-primary-400);
        --sl-color-primary-500: var(--color-primary-500);
        --sl-color-primary-600: var(--color-primary-600);
        --sl-color-primary-700: var(--color-primary-700);
        --sl-color-primary-800: var(--color-primary-800);
        --sl-color-primary-900: var(--color-primary-900);
        --sl-color-primary-950: var(--color-primary-950);

        --sl-panel-background-color: black;

        --sl-input-height-medium: var(--gl-input-height);
        --sl-input-color: var(--gl-input-fg);
        --sl-input-background-color: var(--gl-input-bg);
        --sl-input-color-hover: var(--gl-input-hover-fg, var(--gl-input-fg));
        --sl-input-background-color-hover: var(--gl-input-hover-bg, var(--gl-input-bg));
        --sl-input-color-focus: var(--gl-input-focus-fg, var(--gl-input-fg));
        --sl-input-background-color-focus: var(--gl-input-focus-bg, var(--gl-input-bg));
        --sl-input-color-disabled: var(--gl-input-disabled-fg, var(--gl-disabled-fg));
        --sl-input-background-color-disabled: var(--gl-input-focus-bg, var(--gl-disabled-bg));
        --sl-input-border-color: transparent;
        --sl-input-border-color-hover: transparent;
        --sl-input-border-color-focus: transparent;
        --sl-input-border-color-disabled: transparent;
        --sl-input-label-color: var(--gl-input-fg);
        --sl-input-icon-color: var(--gl-input-fg);
        --sl-input-icon-color-hover: var(--gl-input-hover-fg, var(--gl-input-fg));
        --sl-input-icon-color-focus: var(--gl-input-focus-fg, var(--gl-input-fg));
        --sl-input-placeholder-color: var(--gl-input-placeholder-fg, var(--gl-input-fg));
        --sl-input-placeholder-color-disabled: var(--gl-input-placeholder-fg, var(--gl-input-fg));
        --sl-input-focus-ring-color: var(--gl-focus-color);
    }
`;
