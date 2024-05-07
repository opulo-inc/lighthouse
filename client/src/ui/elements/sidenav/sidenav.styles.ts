/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        gap: var(--spacing);
        background: var(--bg);
        --bg: transparent;
        --bg-hover: var(--sl-color-neutral-100);
    }
`;
