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
        color: var(--fg, inherit);
        user-select: none;

        background: var(--bg, inherit);
    }

    /* Link item */
    a {
        display: flex;
        flex-direction: row;
        gap: 0.5em;
        align-items: baseline;
        padding-block: var(--padding-block);
        padding-inline: var(--padding-inline);
        padding-inline-start: calc(var(--padding-inline) + var(--local-indent));
        color: inherit;
        text-decoration: none;

        --local-indent: calc(var(--indent-size, 0) * var(--depth, 0));

        & slot {
            display: block;
            flex-grow: 1;
        }

        & gl-icon {
            align-self: center;
        }
    }

    :host([selected]) a {
        color: var(--fg-selected, inherit);
        background: var(--bg-selected, inherit);
    }
    :host([disabled]) a {
        color: var(--fg-disabled, inherit);
        cursor: revert;
        background: var(--bg-disabled, inherit);
    }
    :host(:not([disabled])) a:hover {
        color: var(--fg-hover, inherit);
        cursor: pointer;
        background: var(--bg-hover, inherit);
    }

    /* Children */
    :host(:not([open])) slot[name="descendant"] {
        display: none;
    }
`;
