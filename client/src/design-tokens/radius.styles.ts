/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host,
    :root {
        --radius-none: 0;
        --radius-s: var(--size-2);
        --radius-m: var(--size-4);
        --radius-l: var(--size-8);
        --radius-xl: var(--size-16);
        --radius-circle: 50%;
        --radius-pill: 9999px;
    }
`;
