/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        gap: var(--spacing, 0);

        box-sizing: border-box;
        width: fit-content;
        padding: var(--padding-inline, 0) var(--padding-block, 0);
        border: 1px solid transparent;
        border-radius: var(--radius-s);

        --bg: var(--input-bg);

        background: var(--bg);
    }

    :host(:focus-visible) {
        outline: var(--focus-outline);
    }

    :host([horizontal]) {
        --_menu-item-align: center;
        --_menu-item-min-width: min-content;
        flex-direction: row;
    }
`;
