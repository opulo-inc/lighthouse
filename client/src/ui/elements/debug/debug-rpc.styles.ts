/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";
import "../icon/icon";
import "../shoelace";

export default css`
    :host {
        height: 100%;
        display: flex;
        flex-direction: column;
        font-size: 80%;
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

    gl-list {
        display: grid;
        max-height: 100%;
        overflow-y: auto;
        grid-template-columns: min-content max-content 1fr min-content;
        grid-template-rows: min-content;
    }

    gl-list-item {
        display: contents;
        & span {
            display: block;
            padding: var(--sl-spacing-2x-small) var(--sl-spacing-x-small);

            &.truncate {
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            }
        }

        &:nth-child(odd) span {
            background-color: var(--sl-color-neutral-50);
        }
    }
`;
