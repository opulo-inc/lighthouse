/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

/**
 * Minimal base styles for components
 */
export default css`
    *,
    *::before,
    *::after {
        box-sizing: border-box;
        scrollbar-width: inherit;
        scrollbar-color: inherit;
    }

    :host {
        display: block;
    }

    [hidden] {
        display: none !important;
    }

    :not(:defined) {
        color: orange;
        background: orange;
        outline: 3px solid orange;
    }
`;
