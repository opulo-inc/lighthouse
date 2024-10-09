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
        --bg-hover: var(--color-violet-400);
        --fg-selected: inherit;
        --bg-selected: var(--color-violet-300);
        --fg-disabled: var(--color-zinc-600);
        --bg-disabled: transparent;

        width: 100%;
        height: var(--gl-input-height);
        border-bottom: 1px solid var(--gl-shell-bg);
    }

    [part="base"] {
        display: flex;
        flex-direction: row;
        gap: var(--gl-spacing-1);
        align-items: center;

        height: 100%;
    }

    :host([kbd-focus]) {
        outline: var(--gl-kbd-focus-outline);
    }
`;
