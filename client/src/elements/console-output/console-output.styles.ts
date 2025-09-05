/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        overflow: auto scroll;
        display: block;

        width: 100%;
        height: 100%;

        background: var(--shell-bg);
    }

    pre {
        display: block;

        margin: 0;
        padding: var(--spacing-3);

        font-family: var(--font-mono);
        line-height: var(--line-height-m);
        color: white;
        overflow-wrap: normal;
        white-space: pre;
    }

    * {
        overflow-anchor: none;
    }

    #anchor {
        overflow-anchor: auto;
        height: 1px;
    }
`;
