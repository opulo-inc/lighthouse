/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: block;
        width: 100%;
        height: 100%;
    }

    .host-status {
        color: var(--title-bar-title-fg);
    }

    .build-info {
        user-select: all;
        color: var(--title-bar-title-fg);
    }
`;
