/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        gap: var(--spacing);
        padding-block: var(--padding-block);
        padding-inline: calc(var(--padding-inline) * 0.5);
        color: var(--fg, inherit);
        user-select: none;

        background: var(--bg, inherit);
        border: 1px solid transparent;
        border-radius: var(--gl-radius-s);
    }

    :host([selected]) {
        color: var(--fg-selected, inherit);
        background: var(--bg-selected, inherit);
    }
    :host([disabled]) {
        color: var(--fg-disabled, inherit);
        cursor: revert;
        background: var(--bg-disabled, inherit);
    }
    :host(:not([disabled]):hover) {
        color: var(--fg-hover, inherit);
        cursor: pointer;
        background: var(--bg-hover, inherit);
    }
`;
