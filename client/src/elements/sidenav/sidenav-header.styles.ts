/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        user-select: none;

        display: flex;
        flex-direction: column;
        gap: var(--spacing, 0);

        padding-top: var(--gl-spacing-3);

        font-weight: var(--gl-font-weight-bold);
        color: var(--fg, inherit);

        background: var(--bg, inherit);
    }

    div {
        --local-indent: calc(var(--indent-size, 0) * var(--depth, 0));

        display: flex;
        flex-direction: row;
        gap: 0.5em;
        align-items: baseline;

        padding-block: var(--padding-block, 0);
        padding-inline: var(--padding-inline, 0);
        padding-inline-start: calc(var(--padding-inline, 0) + var(--local-indent));

        color: inherit;
        text-decoration: none;

        & slot {
            display: block;
            flex-grow: 1;
        }

        & gl-icon {
            align-self: center;
        }
    }
`;
