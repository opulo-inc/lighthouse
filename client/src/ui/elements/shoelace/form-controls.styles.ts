/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

/**
 * Helper styles for shoelace form controls.
 */
export default css`
    /* Switch controls */
    sl-switch {
        --height: var(--sl-toggle-size-large);
        --thumb-size: var(--height);

        &::part(base) {
            display: flex;
            flex-direction: row-reverse;
            justify-content: space-between;
        }

        &::part(label) {
            font-size: var(--sl-input-label-font-size-medium);
            line-height: inherit;
            margin-inline: 0;
        }
    }

    /* Color picker */
    sl-color-picker {
        &::part(trigger) {
            box-sizing: border-box;
        }
    }
`;
