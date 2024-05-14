/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";
import colorsStyles from "./colors.styles";

/**
 * Global design tokens.
 */

export default css`
    ${colorsStyles}

    :host,
    :root {
        /*
        Spacing
        */
        --gl-spacing-3xs: 0.125rem;
        --gl-spacing-2xs: 0.25rem;
        --gl-spacing-xs: 0.5rem;
        --gl-spacing-s: 0.75rem;
        --gl-spacing-m: 1rem;
        --gl-spacing-l: 1.25rem;
        --gl-spacing-xl: 1.75rem;
        --gl-spacing-2xl: 2.25rem;
        --gl-spacing-3xl: 3rem;
        --gl-spacing-4xl: 4.5rem;

        /*
        Duration
        */
        --gl-duration-xs: 50ms;
        --gl-duration-s: 150ms;
        --gl-duration-m: 250ms;
        --gl-duration-l: 500ms;
        --gl-duration-xl: 1000ms;

        /*
        Typography
        */
        --gl-font-serif: font-family: Constantia, "Lucida Bright", Lucidabright, "Lucida Serif", Lucida, "DejaVu Serif",
            "Bitstream Vera Serif", "Liberation Serif", Georgia, serif;
        --gl-font-sans: "Inter", "Roboto", BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif,
            "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";
        --gl-font-mono: "IBM Plex Mono", ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas,
            "DejaVu Sans Mono", monospace;

        --gl-font-size-2xs: 0.625rem;
        --gl-font-size-xs: 0.75rem;
        --gl-font-size-s: 0.875rem;
        --gl-font-size-m: 1rem;
        --gl-font-size-l: 1.25rem;
        --gl-font-size-xl: 1.5rem;
        --gl-font-size-2xl: 2.25rem;
        --gl-font-size-3xl: 3rem;
        --gl-font-size-4xl: 4.5rem;

        --gl-font-weight-light: 300;
        --gl-font-weight-normal: 400;
        --gl-font-weight-semibold: 500;
        --gl-font-weight-bold: 700;

        --gl-letter-spacing-xs: -0.03em;
        --gl-letter-spacing-s: -0.015em;
        --gl-letter-spacing-m: normal;
        --gl-letter-spacing-l: 0.075em;
        --gl-letter-spacing-xl: 0.15em;

        --gl-line-height-xs: 1;
        --gl-line-height-s: 1.25;
        --gl-line-height-m: 1.6;
        --gl-line-height-l: 1.8;
        --gl-line-height-xl: 2.2;

        /*
        Border radius
        */
        --gl-border-radius-xs: 0.1rem;
        --gl-border-radius-s: 0.1875rem;
        --gl-border-radius-m: 0.25rem;
        --gl-border-radius-l: 0.5rem;
        --gl-border-radius-xl: 1rem;
        --gl-border-radius-circle: 50%;
        --gl-border-radius-pill: 9999px;

        /*
        Global colors
        */
        --gl-bg: var(--color-black);
        --gl-fg: var(--color-white);
        --gl-accent-color: var(--color-cyan-600);
        --gl-focus-color: var(--color-cyan-600);
        --gl-error-color: var(--color-rose-500);
        --gl-disabled-fg: var(--color-gray-700);
        --gl-disabled-bg: var(--color-not-black);

        /*
        <gl-text-input> & friends
        */
        --gl-input-fg: var(--gl-fg);
        --gl-input-bg: var(--color-not-black);
        --gl-input-placeholder-fg: orange;
        --gl-input-disabled-fg: var(--gl-disabled-fg);
        --gl-input-disabled-bg: var(--gl-disabled-bg);
        --gl-input-error-msg-fg: white;
        --gl-input-error-msg-bg: var(--gl-error-color);

        --gl-input-height: 2rem;
        --gl-input-padding: var(--gl-spacing-3xs) var(--gl-spacing-2xs);
        --gl-input-internal-spacing: var(--gl-spacing-xs);

        /*
        <gl-button> & friends
        */
        --gl-button-padding: var(--gl-spacing-3xs) var(--gl-spacing-xs);
        --gl-button-internal-spacing: var(--gl-input-internal-spacing);
        --gl-button-icon-size: 120%;

        --gl-button-fg: var(--gl-fg);
        --gl-button-bg: var(--color-violet-300);
        --gl-button-hover-fg: var(--color-violet-200);
        --gl-button-quiet-fg: var(--color-violet-700);
        --gl-button-quiet-hover-fg: var(--color-violet-600);

        --gl-button-disabled-fg: var(--gl-disabled-fg);
        --gl-button-disabled-bg: var(--gl-disabled-bg);
        --gl-button-disabled-quiet-fg: var(--color-gray-400);

        --gl-button-accent-fg: var(--gl-fg);
        --gl-button-accent-bg: var(--color-sky-300);
        --gl-button-accent-hover-fg: var(--color-sky-200);
        --gl-button-accent-quiet-fg: var(--color-sky-700);
        --gl-button-accent-quiet-hover-fg: var(--color-sky-600);

        --gl-button-secondary-fg: var(--gl-fg);
        --gl-button-secondary-bg: var(--color-gray-300);
        --gl-button-secondary-hover-fg: var(--color-gray-200);
        --gl-button-secondary-quiet-fg: var(--color-gray-700);
        --gl-button-secondary-quiet-hover-fg: var(--color-gray-600);

        --gl-button-negative-fg: var(--gl-fg);
        --gl-button-negative-bg: var(--color-rose-300);
        --gl-button-negative-hover-fg: var(--color-rose-200);
        --gl-button-negative-quiet-fg: var(--color-rose-700);
        --gl-button-negative-quiet-hover-fg: var(--color-rose-600);

        --gl-button-action-padding: var(--gl-spacing-3xs);
        --gl-button-action-icon-size: 120%;

        --gl-button-toggle-padding: var(--gl-spacing-3xs);
        --gl-button-toggle-icon-size: 120%;
        --gl-button-toggle-fg: var(--color-gray-700);
        --gl-button-toggle-bg: transparent;
        --gl-button-toggle-hover-fg: var(--color-gray-900);
        --gl-button-toggle-hover-bg: var(--color-violet-200);
        --gl-button-toggle-active-fg: var(--color-white);
        --gl-button-toggle-active-bg: var(--color-sky-200);
    }
`;
