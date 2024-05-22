/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: block;
        margin-block: calc(var(--spacing) * 2);
        margin-inline: var(--padding-inline);
        border-bottom: 1px solid var(--color-gray-400);
    }
`;
