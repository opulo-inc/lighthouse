/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --fg: var(--fg-base, white);
        --bg: var(--bg-base, transparent);
        --cursor: inherit;

        user-select: none;

        display: flex;
        flex-direction: column;
        gap: var(--spacing, 0);

        border-radius: var(--gl-radius-s);
    }

    /* Link item */
    a {
        --local-indent: calc(var(--indent-size, 0) * var(--depth, 0));

        cursor: var(--cursor);

        display: flex;
        flex-direction: row;
        gap: 0.5em;
        align-items: baseline;

        padding-block: var(--padding-block, 0);
        padding-inline: var(--padding-inline, 0);
        padding-inline-start: calc(var(--padding-inline, 0) + var(--local-indent));

        color: var(--fg);
        text-decoration: none;

        background: var(--bg, inherit);
        border-radius: var(--gl-radius-s);

        & slot {
            display: block;
            flex-grow: 1;
        }

        & gl-icon {
            align-self: center;
        }
    }

    :host([selected]) {
        --fg: var(--fg-selected, inherit);
        --bg: var(--bg-selected, inherit);
    }
    :host([disabled]) {
        --cursor: revert;
        --fg: var(--fg-disabled, inherit);
        --bg: var(--bg-disabled, inherit);
    }
    :host(:not([disabled]):hover) {
        --cursor: pointer;
        --fg: var(--fg-hover, inherit);
        --bg: var(--bg-hover, inherit);
    }

    /* Children */
    :host(:not([open])) slot[name="descendant"] {
        display: none;
    }
    :host([open]) {
        background: var(--color-zinc-100);
    }
    :host([open]:hover) {
        --bg: var(--color-zinc-200);
    }
`;
