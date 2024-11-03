/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host,
    :root {
        --font-serif: Constantia, "Lucida Bright", Lucidabright, "Lucida Serif", Lucida, "DejaVu Serif",
            "Bitstream Vera Serif", "Liberation Serif", Georgia, serif;
        --font-sans: "Inter", "Roboto", BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif,
            "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";
        --font-mono: "IBM Plex Mono", ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas,
            "DejaVu Sans Mono", monospace;
        --font-decorative: Figtree, "Roboto", BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif,
            "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";

        --font-size-2xs: 0.625rem; /* 10px */
        --font-size-xs: 0.75rem; /* 12px */
        --font-size-s: 0.875rem; /* 14px */
        --font-size-m: 1rem; /* 1rem = 16px */
        --font-size-l: 1.25rem; /* 20px */
        --font-size-xl: 1.5rem; /* 24px */
        --font-size-2xl: 2.25rem; /* 36px */
        --font-size-3xl: 3rem; /* 48px */
        --font-size-4xl: 4.5rem; /* 72px */

        --font-weight-light: 300;
        --font-weight-normal: 400;
        --font-weight-semibold: 500;
        --font-weight-bold: 700;

        --line-height-xs: 1;
        --line-height-s: 1.25;
        --line-height-m: 1.4;
        --line-height-l: 1.6;
        --line-height-xl: 2;

        --letter-spacing-xs: -0.03em;
        --letter-spacing-s: -0.015em;
        --letter-spacing-m: normal;
        --letter-spacing-l: 0.075em;
        --letter-spacing-xl: 0.15em;

        font-family: var(--font-sans);
        font-size: var(--font-size-m);
        font-weight: var(--font-weight-normal);
        line-height: var(--line-height-m);
        letter-spacing: var(--letter-spacing-m);
    }
`;
