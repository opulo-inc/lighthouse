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
        --gl-message-bg: var(--color-zinc-200);
        --gl-message-fg: var(--color-white);
        --gl-message-padding: var(--gl-spacing-5);
        --gl-message-radius: var(--gl-radius-m);
    }
`;
