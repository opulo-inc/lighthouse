/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        padding: var(--sl-spacing-small);
    }

    .feeders {
        display: grid;
        grid-template-columns: repeat(10, 1fr);
    }
`;
