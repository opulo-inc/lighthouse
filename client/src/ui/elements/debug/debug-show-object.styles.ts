/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "base/lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        font-size: var(--sl-font-size-small);
    }

    ul,
    li {
        all: unset;
        box-sizing: inherit;
        font: inherit;
    }

    ul {
        background-color: var(--sl-color-neutral-50);
        display: grid;
        grid-template-columns: min-content auto;
        grid-template-rows: min-content;
    }

    li {
        display: contents;
    }

    li:nth-child(even) span {
        background-color: var(--sl-color-neutral-100);
    }

    li span {
        display: block;
        padding: var(--sl-spacing-x-small);
    }

    span.key {
        font-weight: bold;
    }

    span.value:has(ul) {
        padding-inline: 0;
        padding-block: 0;
    }
`;
