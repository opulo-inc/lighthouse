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
    }

    :host(:not([expanded])) slot[name="descendant"] {
        display: none;
    }

    :host([selected]) a {
        color: cyan;
    }

    a {
        display: block;
        padding-inline: var(--padding-inline);
        padding-block: var(--padding-block);
        cursor: pointer;

        &:hover {
            background: var(--bg-hover);
        }
    }
    a:hover {
        background: var(--bg-hover);
    }

    ::slotted(gl-sidenav-item) {
        padding-inline-start: 0.5em;
    }
`;
