/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    table {
        margin-block: var(--gl-spacing-m);
        max-width: 100%;
        overflow: auto;
        border-collapse: collapse;
        border-spacing: 0;
        font-size: inherit;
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

        & th,
        td {
            border-color: inherit;
            border-style: inherit;
            padding: var(--gl-spacing-2) var(--gl-spacing-5);
            background: transparent;
            min-width: 8rem;

            &:not([align]) {
                text-align: left;
            }

            &.is-clipped {
                white-space: nowrap;
                max-width: 20vw;
                overflow-x: hidden;
                text-overflow: ellipsis;
            }
        }

        & th {
            border-width: 0 0 2px;
        }

        & td {
            border-width: 0 0 1px;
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
            margin: 0;
            padding: 0;
            max-width: unset;
        }

        &.is-high-density {
            white-space: wrap;
            font-family: var(--gl-font-mono);
            font-size: var(--gl-font-size-xs);
            padding: 0.25em 0.5em;

            & th,
            td {
                width: fit-content;
                min-width: 100px;
            }
        }
    }
`;
