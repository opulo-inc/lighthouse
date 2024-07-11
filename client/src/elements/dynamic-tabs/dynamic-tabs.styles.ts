/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        width: 100%;
        height: var(--gl-input-height);
    }

    gl-miniscroll {
        height: 100%;
    }

    [part="base"] {
        display: flex;
        flex-direction: row;
        gap: 1px;
        align-items: center;

        height: 100%;
    }
`;
