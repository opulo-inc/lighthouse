/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "lit";

/**
 * Theming and design tokens.
 *
 * This should be added into <gl-app>'s styles.
 */
export default css`
    :host {
        --sl-font-serif: font-family: Constantia, "Lucida Bright", Lucidabright,
            "Lucida Serif", Lucida, "DejaVu Serif", "Bitstream Vera Serif",
            "Liberation Serif", Georgia, serif;
        --sl-font-sans: "Inter", "Roboto", BlinkMacSystemFont, "Segoe UI",
            Roboto, Helvetica, Arial, sans-serif, "Apple Color Emoji",
            "Segoe UI Emoji", "Segoe UI Symbol";
        --sl-font-mono: "IBM Plex Mono", ui-monospace, "Cascadia Code",
            "Source Code Pro", Menlo, Consolas, "DejaVu Sans Mono", monospace;

        font-family: var(--sl-font-sans);
        font-size: var(--sl-font-size-medium);
        font-weight: var(--sl-font-weight-normal);
        line-height: var(--sl-line-height-normal);
        letter-spacing: var(--sl-letter-spacing-normal);
    }
`;
