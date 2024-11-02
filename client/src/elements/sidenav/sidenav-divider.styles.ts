/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: block;
        margin-block: calc(var(--spacing, 0) * 2);
        margin-inline: var(--padding-inline, 0);
        border-bottom: 1px solid var(--color-gray-400);
    }
`;
