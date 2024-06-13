/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements/icon/icon";
import "@glimmer/elements/shoelace";
import { css } from "@glimmer/lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        height: 100%;
        font-size: 80%;
    }

    .rpc-log {
        font-family: var(--sl-font-mono);
        letter-spacing: var(--sl-letter-spacing-dense);
    }

    .rpc-status {
        padding: var(--gl-spacing-2);
        color: var(--sl-color-neutral-900);
        white-space: nowrap;
    }
    .rpc-status.ready {
        color: var(--sl-color-success-600);
    }
    .rpc-status.closed {
        color: var(--sl-color-danger-600);
    }

    gl-list {
        display: grid;
        grid-template-rows: min-content;
        grid-template-columns: min-content max-content 1fr min-content;
        max-height: 100%;
        overflow-y: auto;
    }

    gl-list-item {
        display: contents;
        & span {
            display: flex;
            align-items: center;
            padding: var(--gl-spacing-1) var(--gl-spacing-2);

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
