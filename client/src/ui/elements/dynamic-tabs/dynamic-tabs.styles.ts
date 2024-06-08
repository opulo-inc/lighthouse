/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        width: 100%;
        height: var(--gl-input-height);
    }

    gl-miniscroll {
        height: 100%;
    }

    [part="base"] {
        height: 100%;
        display: flex;
        flex-direction: row;
        align-items: center;
        gap: 1px;
    }
`;
