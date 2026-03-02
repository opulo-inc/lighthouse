/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    .table-scroll-x {
        overflow-x: auto;
        display: grid;
        width: 100%;
    }

    table {
        --fg: var(--color-white);
        --bg: var(--color-transparent);
        --hover-bg: var(--color-zinc-100);
        --header-fg: var(--color-primary-700);
        --border-color: var(--color-zinc-200);
        --border-width: 1px;
        --cell-padding: var(--spacing-2) var(--spacing-3);

        border-spacing: 0;
        border-collapse: collapse;

        max-width: 100%;
        margin-block: var(--spacing-5);
        border-color: transparent;
        border-width: 0;

        font-size: var(--font-size-m);
        color: var(--fg);

        caption {
            border-bottom: var(--border-width) solid var(--header-fg);

            font-size: var(--font-size-m);
            font-weight: var(--font-weight-bold);
            color: var(--header-fg);
            text-align: left;
        }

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

        > tr,
        > td,
        > th {
            color: red !important;
        }

        th,
        td {
            min-width: 2ch;
            padding: var(--cell-padding);
            border-color: inherit;
            border-style: inherit;
            border-width: 0 0 var(--border-width) 0;

            font-weight: inherit;
            text-align: left;

            background: var(--bg);

            > gl-icon {
                /* TODO: This is needed because gl-icon defaults to inline-block, but I'm not actually sure that's the best value for it. */
                display: block;
            }

            > gl-badge {
                display: flex;
            }

            &[align="left"] {
                text-align: left;

                > gl-badge {
                    justify-self: start;
                }
            }
            &[align="right"] {
                text-align: right;

                > gl-badge {
                    justify-self: end;
                }
            }
            &[align="center"] {
                text-align: center;

                > gl-badge {
                    justify-self: center;
                }
            }

            &.is-nowrap {
                width: 0;
                white-space: nowrap;
            }

            &.is-clipped {
                overflow-x: hidden;
                max-width: 20vw;
                text-overflow: ellipsis;
                white-space: nowrap;
            }
        }

        td {
            color: var(--fg);
        }

        th {
            color: var(--header-fg);
        }

        &.is-striped {
            tr:nth-child(2n) {
                --bg: var(--color-not-black);
            }
        }

        tbody tr:not(:has(th[scope="rowgroup"])) {
            &:hover,
            &[aria-selected] {
                --bg: var(--hover-bg);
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

        &.has-fitted-columns {
            td,
            th {
                width: 0;
                padding-inline: var(--size-16);
                white-space: nowrap;

                &:first-child {
                    padding-inline-start: var(--size-4);
                }
                &:last-child {
                    padding-inline-end: var(--size-4);
                }

                &.grow {
                    overflow: hidden;

                    width: auto;
                    min-width: 15ch;
                    max-width: 0;

                    text-overflow: ellipsis;
                }
            }
        }
    }
`;
