/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        gap: var(--spacing);
        padding: var(--padding);
        background: var(--gl-input-bg);
        border: 1px solid transparent;
        border-radius: var(--gl-radius-s);

        --fg: var(--color-white);
        --bg: transparent;
        --fg-hover: inherit;
        --bg-hover: var(--color-neutral-300);
        --fg-selected: inherit;
        --bg-selected: var(--color-primary-200);
        --fg-disabled: var(--color-neutral-600);
        --bg-disabled: inherit;
    }
`;
