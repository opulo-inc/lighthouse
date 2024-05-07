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
        background: var(--bg);
        color: var(--fg, red);
        user-select: none;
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
        padding-inline-start: calc(var(--padding-inline) + var(--indent, 0em));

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
    :host(:not([disabled])) a:hover {
        color: var(--fg-hover, inherit);
        background: var(--bg-hover, inherit);
        cursor: pointer;
    }

    :host([disabled]) a {
        color: var(--fg-disabled, inherit);
        background: var(--bg-disabled, inherit);
        cursor: revert;
    }

    /* Children */
    ::slotted(gl-sidenav-item) {
        --indent: 0.5em;
    }

    :host(:not([expanded])) slot[name="descendant"] {
        display: none;
    }
`;
