/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        gap: var(--spacing);
        width: fit-content;
        padding: var(--padding-inline) var(--padding-block);
        background: var(--gl-input-bg);
        border: 1px solid transparent;
        border-radius: var(--gl-radius-s);
    }

    :host(:focus),
    :host(:focus-within) {
        outline: var(--gl-focus-outline);
    }
`;
