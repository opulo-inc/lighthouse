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

        --fg: var(--sl-color-neutral-900);
        --bg: transparent;
        --fg-hover: inherit;
        --bg-hover: var(--sl-color-neutral-200);
        --fg-selected: inherit;
        --bg-selected: var(--sl-color-neutral-100);
        --fg-disabled: var(--sl-color-neutral-600);
        --bg-disabled: inherit;
        --indent-size: 0.75em;
    }
`;
