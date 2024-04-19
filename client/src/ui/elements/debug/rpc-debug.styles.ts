/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "lit";
import "../../internals/shoelace";
import "../icon/icon";

export default css`
    :host {
        height: 100%;
        display: flex;
        flex-direction: column;
    }

    .rpc-status {
        color: var(--sl-color-neutral-900);
        white-space: nowrap;
        padding: var(--sl-spacing-x-small);
    }
    .rpc-status.ready {
        color: var(--sl-color-success-600);
    }
    .rpc-status.closed {
        color: var(--sl-color-danger-600);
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
        max-height: 100%;
        overflow-y: auto;
        grid-template-columns: min-content min-content 1fr min-content;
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

    li span.truncate {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
`;
