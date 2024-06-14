/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

/**
 * Helper styles for shoelace form controls.
 */
export default css`
    /* Color picker */
    sl-color-picker {
        &::part(trigger) {
            box-sizing: border-box;
        }
    }
`;
