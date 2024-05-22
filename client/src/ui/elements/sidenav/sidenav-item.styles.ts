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
        user-select: none;

        background: var(--bg, inherit);
        color: var(--fg, inherit);
    }

    /* Link item */
    a {
        color: inherit;
        text-decoration: none;
        display: flex;
        flex-direction: row;
        align-items: baseline;
        gap: 0.5em;
        padding-inline: var(--padding-inline);
        padding-block: var(--padding-block);

        --local-indent: calc(var(--indent-size, 0) * var(--depth, 0));
        padding-inline-start: calc(var(--padding-inline) + var(--local-indent));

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
        background: var(--bg-disabled, inherit);
        cursor: revert;
    }
    :host(:not([disabled])) a:hover {
        color: var(--fg-hover, inherit);
        background: var(--bg-hover, inherit);
        cursor: pointer;
    }

    /* Children */
    :host(:not([open])) slot[name="descendant"] {
        display: none;
    }
`;
