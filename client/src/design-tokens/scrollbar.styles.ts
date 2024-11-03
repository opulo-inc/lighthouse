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
        --scrollbar-color: var(--color-zinc-400) transparent;
        --scrollbar-width: thin;

        scrollbar-color: var(--scrollbar-color, inherit);
        scrollbar-width: var(--scrollbar-width, inherit);
    }
`;
