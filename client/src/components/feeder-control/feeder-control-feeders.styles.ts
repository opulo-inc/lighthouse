/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    gl-panel {
        min-width: var(--size-container-4);
    }

    .feeders {
        display: grid;
        grid-template-columns: repeat(10, 1fr);
    }
`;
