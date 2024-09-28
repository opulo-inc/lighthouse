/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    *,
    :host,
    :root {
        --gl-scrollbar-color: var(--color-zinc-400) transparent;
        --gl-scrollbar-width: thin;

        scrollbar-color: var(--gl-scrollbar-color, inherit);
        scrollbar-width: var(--gl-scrollbar-width, inherit);
    }
`;
