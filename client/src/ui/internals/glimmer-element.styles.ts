/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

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
    }

    [hidden] {
        display: none !important;
    }

    .is-monospace {
        font-family: var(--sl-font-mono);
        letter-spacing: var(--sl-letter-spacing-dense);
    }
`;
