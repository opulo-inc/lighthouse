/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        height: 100%;
    }

    [part="main"] {
        overflow: hidden;
        height: 100%;
    }

    [part="left"] {
        max-width: 66%;
    }

    [part="right"] {
        border-left: 1px solid var(--shell-bg);
    }

    gl-tabnav {
        padding: var(--spacing-3);
    }

    [part="panels"] {
        overflow-y: scroll;
        display: block;

        height: 100%;
        padding-block: var(--spacing-3);
        padding-inline: var(--spacing-5);
    }

    h3 {
        margin: 0;
        color: var(--color-primary-700);
    }
`;
