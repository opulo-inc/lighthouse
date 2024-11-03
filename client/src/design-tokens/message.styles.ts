/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host,
    :root {
        /* <gl-message> */
        --message-bg: var(--color-zinc-200);
        --message-fg: var(--color-white);
        --message-padding: var(--spacing-5);
        --message-radius: var(--radius-m);
    }
`;
