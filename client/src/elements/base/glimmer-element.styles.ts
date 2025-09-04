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
        scrollbar-color: var(--scrollbar-color, inherit);
        scrollbar-width: var(--scrollbar-width, inherit);
        box-sizing: border-box;
    }

    :host {
        display: block;
    }

    [hidden] {
        display: none !important;
    }

    :not(:defined) {
        display: block;

        width: 200px;
        height: 200px;

        color: orange;

        background: orange;
        outline: 3px solid orange;
    }
`;
