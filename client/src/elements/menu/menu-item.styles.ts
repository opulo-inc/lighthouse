/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --fg: var(--color-white);
        --bg: transparent;
        --fg-hover: inherit;
        --bg-hover: var(--color-neutral-300);
        --fg-selected: inherit;
        --bg-selected: var(--color-primary-200);
        --fg-disabled: var(--color-neutral-600);
        --bg-disabled: inherit;

        user-select: none;

        display: flex;
        flex-direction: column;
        gap: var(--spacing, 0);

        min-width: 8ch;
        padding-block: var(--padding-block, 0);
        padding-inline: var(--padding-inline, 0);

        color: var(--fg, inherit);

        background: var(--bg, inherit);
        border: 1px solid transparent;
        border-radius: var(--gl-radius-s);
    }

    [part="base"] {
        display: flex;
        flex-direction: row;
        gap: var(--gl-spacing-2);
        align-items: center;
        justify-content: flex-start;
    }

    [part="content"] {
        display: flex;
        flex: 1;
        flex-direction: column;
        gap: 0.1rem;
        align-items: var(--_menu-item-align, start);

        ::slotted(code) {
            font-size: 90%;
        }

        ::slotted(gl-icon) {
            background: teal !important;
        }
    }

    [part="icon"] {
        display: flex;
        place-items: center;
        font-size: 120%;
    }

    :host([selected]) {
        color: var(--fg-selected, inherit);
        background: var(--bg-selected, inherit);
    }
    :host([disabled]) {
        cursor: revert;
        color: var(--fg-disabled, inherit);
        background: var(--bg-disabled, inherit);
    }
    :host(:not([disabled]):hover) {
        cursor: pointer;
        color: var(--fg-hover, inherit);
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
