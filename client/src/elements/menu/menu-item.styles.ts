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
        gap: var(--spacing);
        min-width: 8ch;
        padding-block: var(--padding-block);
        padding-inline: var(--padding-inline);
        color: var(--fg, inherit);
        user-select: none;

        background: var(--bg, inherit);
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

    .base {
        display: flex;
        flex-direction: row;
        gap: var(--gl-spacing-2);
        align-items: center;
        justify-content: space-between;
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

    :host(:focus) {
        outline: var(--gl-focus-outline);
    }
    :host([kbdFocus]) {
        outline: var(--gl-kbd-focus-outline);
    }

    gl-popover {
        overflow-x: hidden;
        padding: 1px;
    }
`;
