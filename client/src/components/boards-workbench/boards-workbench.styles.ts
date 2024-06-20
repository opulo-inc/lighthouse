/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        height: 100%;
    }

    main {
        display: block;
        flex: 1;
        width: 100%;
        overflow: auto;
    }
`;
