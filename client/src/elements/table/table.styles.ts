/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    table {
        --fg: var(--color-white);
        --hover-bg: var(--color-zinc-50);
        --header-fg: var(--color-primary-700);
        --border-color: var(--color-zinc-200);
        --border-width: 1px;
        --cell-padding: var(--gl-spacing-2) var(--gl-spacing-3);

        max-width: 100%;
        margin-block: var(--gl-spacing-m);
        overflow: auto;
        font-size: var(--gl-font-size-s);
        border-spacing: 0;
        border-collapse: collapse;
        border-color: transparent;
        border-width: 0;
        color: var(--fg);

        & tr {
            border-color: var(--border-color);
            border-style: solid;
            border-width: 0;
        }

        & th {
            border-width: 0 0 var(--border-width) 0;
        }

        & td {
            border-width: 0 0 var(--border-width) 0;
        }

        & th,
        td {
            min-width: 2rem;
            padding: var(--cell-padding);
            background: transparent;
            border-color: inherit;
            border-style: inherit;
            font-weight: inherit;

            &:not([align]) {
                text-align: left;
            }
            [align="right"] {
                text-align: right;
            }
            [align="center"] {
                text-align: center;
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
            color: var(--header-fg);
            font-weight: inherit;
        }

        & tbody {
            & tr {
                &:hover,
                &[aria-selected] {
                    background: var(--hover-bg);
                }
            }
        }

        &.is-striped {
            & tr:nth-child(2n) {
                background: var(--color-not-black);
            }
        }

        &.is-full-width {
            width: 100%;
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
            }
        }
    }
`;
