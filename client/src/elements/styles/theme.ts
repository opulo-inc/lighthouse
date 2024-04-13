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
        --MONO: 0;
        --slnt: 0;
        --sl-font-mono: "Recursive", Consolas, "Liberation Mono", Menlo,
            monospace;
        --sl-font-sans: "Recursive", -apple-system, BlinkMacSystemFont,
            "Segoe UI", Roboto, Helvetica, Arial, sans-serif,
            "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";
        --sl-font-serif: Georgia, "Times New Roman", serif;

        font-family: var(--sl-font-sans);
        font-size: var(--sl-font-size-medium);
        font-weight: var(--sl-font-weight-normal);
        line-height: var(--sl-line-height-normal);
        letter-spacing: var(--sl-letter-spacing-normal);
    }

    *,
    *:before,
    *:after {
        font-variation-settings:
            "MONO" var(--MONO),
            "slnt" var(--slnt);
    }
`;
