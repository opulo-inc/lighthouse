/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --fg-base: var(--color-zinc-900);
        --bg-base: transparent;
        --fg-hover: var(--color-white);
        --bg-hover: var(--color-violet-200);
        --fg-selected: inherit;
        --bg-selected: var(--color-violet-100);
        --fg-disabled: var(--color-zinc-600);
        --bg-disabled: inherit;
        --indent-size: 0.75em;

        display: flex;
        flex-direction: column;
        gap: var(--spacing, 0);
        box-sizing: border-box;
    }
`;
