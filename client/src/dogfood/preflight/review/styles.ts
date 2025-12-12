/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

// TODO: At some point most, if not all of this, should be pulled into table.styles.ts.
export default css`
    .table-scroll {
        width: 100%;
        max-width: 100%;
        overflow-x: auto;
    }

    table {
        max-width: 100%;

        caption {
            text-align: left;
            font-size: var(--font-size-m);
            font-weight: var(--font-weight-bold);
            color: var(--color-primary-700);
            border-bottom: 1px solid var(--color-primary-700);
        }

        td,
        th {
            height: var(--input-height);
            white-space: nowrap;
            width: 0px;

            padding-inline: var(--size-16);

            &:first-child {
                padding-inline-start: var(--size-4);
            }
            &:last-child {
                padding-inline-end: var(--size-4);
            }

            &.flex {
                width: auto;
                max-width: 0px;
                min-width: 25ch;
                text-overflow: ellipsis;
                overflow: hidden;
            }
        }
    }
`;
