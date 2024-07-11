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

        background: rgb(51 51 51);
    }

    pre {
        display: block;

        margin: 0;
        padding: 0.5rem;

        font-family: "IBM Plex Mono", monospace;
        line-height: 1.5;
        color: white;
        word-wrap: normal;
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
