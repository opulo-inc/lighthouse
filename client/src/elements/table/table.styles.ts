/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    table {
        --fg: var(--color-white);
        --bg: var(--color-transparent);
        --hover-bg: var(--color-zinc-100);
        --header-fg: var(--color-primary-700);
        --border-color: var(--color-zinc-200);
        --border-width: 1px;
        --cell-padding: var(--spacing-2) var(--spacing-3);

        overflow: auto;
        border-spacing: 0;
        border-collapse: collapse;

        max-width: 100%;
        margin-block: var(--spacing-5);
        border-color: transparent;
        border-width: 0;

        font-size: var(--font-size-m);
        color: var(--fg);

        thead,
        tbody {
            border-color: inherit;
            border-style: inherit;
            border-width: 0;
        }

        tr {
            border-color: var(--border-color);
            border-style: solid;
            border-width: 0;
        }

        th,
        td {
            min-width: 2rem;
            padding: var(--cell-padding);
            border-color: inherit;
            border-style: inherit;
            border-width: 0 0 var(--border-width) 0;

            font-weight: inherit;
            color: var(--fg);
            text-align: left;

            background: var(--bg);

            &[align="right"] {
                text-align: right;
            }
            &[align="center"] {
                text-align: center;
            }

            &.is-clipped {
                overflow-x: hidden;
                max-width: 20vw;
                text-overflow: ellipsis;
                white-space: nowrap;
            }

            > gl-icon {
                /* TODO: This is needed because gl-icon defaults to inline-block, but I'm not actually sure that's the best value for it. */
                display: block;

                /* TODO: More hacks... oof */
                &:only-child {
                    display: inline-block;
                    line-height: inherit;
                }
            }
        }

        thead {
            th,
            td {
                font-weight: inherit;
                color: var(--header-fg);
            }
        }

        tbody {
            tr {
                &:hover,
                &[aria-selected] {
                    --bg: var(--hover-bg);
                }

                &:has(th[scope="rowgroup"]) {
                    --fg: var(--header-fg);
                    font-weight: inherit;
                }
            }
        }

        &.is-striped {
            tr:nth-child(2n) {
                --bg: var(--color-not-black);
            }
        }

        &.is-full-width {
            width: 100%;
            margin: 0;
            padding: 0;
        }

        &.is-high-density {
            padding: 0.25em 0.5em;
            font-family: var(--font-mono);
            font-size: var(--font-size-s);
            white-space: wrap;

            th,
            td {
                width: fit-content;
            }
        }
    }
`;
