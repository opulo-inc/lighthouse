/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "lit";

/**
 * Minimal base styles for compoonents
 */
export default css`
    :host *,
    :host *::before,
    :host *::after {
        box-sizing: inherit;
    }

    :host {
        display: block;
        font-family: var(--sl-font-sans);
        font-size: var(--sl-font-size-medium);
        font-weight: var(--sl-font-weight-normal);
        line-height: var(--sl-line-height-normal);
    }

    [hidden] {
        display: none !important;
    }
`;
