/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        width: 100%;
        height: 100%;
    }

    [part="base"] {
        display: flex;
        flex-direction: row;
        height: 100%;
        align-items: baseline;
        gap: 1px;
    }
`;
