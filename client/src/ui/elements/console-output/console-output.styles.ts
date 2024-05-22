/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: block;
        width: 100%;
        height: 100%;
        overflow: auto scroll;
        background: rgb(51 51 51);
    }

    pre {
        display: block;
        padding: 0.5rem;
        margin: 0;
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
