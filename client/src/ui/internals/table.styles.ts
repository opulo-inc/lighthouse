/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    table {
        max-width: 100%;
        margin-block: var(--gl-spacing-m);
        overflow: auto;
        font-size: inherit;
        border-spacing: 0;
        border-collapse: collapse;
        border-color: var(--color-gray-300);
        border-style: solid;
        border-width: 0;

        & tr {
            border-color: inherit;
            border-style: inherit;
            border-width: 0;

            &:hover,
            &[aria-selected] {
                background: var(--color-purple-50);
            }
        }

        & th {
            border-width: 0 0 2px;
        }

        & td {
            border-width: 0 0 1px;
        }

        & th,
        td {
            min-width: 8rem;
            padding: var(--gl-spacing-2) var(--gl-spacing-5);
            background: transparent;
            border-color: inherit;
            border-style: inherit;

            &:not([align]) {
                text-align: left;
            }

            &.is-clipped {
                max-width: 20vw;
                overflow-x: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            }
        }

        & thead,
        tbody {
            border-color: inherit;
            border-style: inherit;
            border-width: 0;
        }

        & thead {
            border-color: var(--color-gray-300);
        }

        &.is-striped {
            & tr:nth-child(2n) {
                background: var(--color-not-black);
            }
        }

        &.is-full-width {
            max-width: unset;
            padding: 0;
            margin: 0;
        }

        &.is-high-density {
            padding: 0.25em 0.5em;
            font-family: var(--gl-font-mono);
            font-size: var(--gl-font-size-xs);
            white-space: wrap;

            & th,
            td {
                width: fit-content;
                min-width: 100px;
            }
        }
    }
`;
