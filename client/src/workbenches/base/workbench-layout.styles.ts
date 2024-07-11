/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        overflow: hidden;
        display: grid;
        grid-template:
            "header header" min-content
            "nav main" 1fr
            / max-content 1fr;

        width: 100%;
        height: 100%;
    }

    [part="header"] {
        grid-area: header;
    }

    [part="nav"] {
        overflow-y: auto;
        grid-area: nav;

        height: 100%;
        padding: var(--gl-spacing-3);

        border-right: 1px solid var(--gl-shell-bg);
    }

    [part="main"] {
        overflow: auto;
        grid-area: main;
        width: 100%;
        height: 100%;
    }
`;
