/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host,
    :root {
        --gl-font-serif: Constantia, "Lucida Bright", Lucidabright, "Lucida Serif", Lucida, "DejaVu Serif",
            "Bitstream Vera Serif", "Liberation Serif", Georgia, serif;
        --gl-font-sans: "Inter", "Roboto", BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif,
            "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";
        --gl-font-mono: "IBM Plex Mono", ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas,
            "DejaVu Sans Mono", monospace;
        --gl-font-decorative: Figtree, "Roboto", BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif,
            "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";

        --gl-font-size-2xs: 0.625rem; /* 10px */
        --gl-font-size-xs: 0.75rem; /* 12px */
        --gl-font-size-s: 0.875rem; /* 14px */
        --gl-font-size-m: 1rem; /* 1rem = 16px */
        --gl-font-size-l: 1.25rem; /* 20px */
        --gl-font-size-xl: 1.5rem; /* 24px */
        --gl-font-size-2xl: 2.25rem; /* 36px */
        --gl-font-size-3xl: 3rem; /* 48px */
        --gl-font-size-4xl: 4.5rem; /* 72px */

        --gl-font-weight-light: 300;
        --gl-font-weight-normal: 400;
        --gl-font-weight-semibold: 500;
        --gl-font-weight-bold: 700;

        --gl-line-height-xs: 1;
        --gl-line-height-s: 1.25;
        --gl-line-height-m: 1.4;
        --gl-line-height-l: 1.6;
        --gl-line-height-xl: 2;

        --gl-letter-spacing-xs: -0.03em;
        --gl-letter-spacing-s: -0.015em;
        --gl-letter-spacing-m: normal;
        --gl-letter-spacing-l: 0.075em;
        --gl-letter-spacing-xl: 0.15em;

        font-family: var(--gl-font-sans);
        font-size: var(--gl-font-size-m);
        font-weight: var(--gl-font-weight-normal);
        line-height: var(--gl-line-height-m);
        letter-spacing: var(--gl-letter-spacing-m);
    }
`;
