/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

// TODO: At some point most, if not all of this, should be pulled into table.styles.ts.
export default css`
    .table-scroll {
        overflow-x: auto;
        width: 100%;
        max-width: 100%;
    }

    table {
        max-width: 100%;

        caption {
            border-bottom: 1px solid var(--color-primary-700);
            font-size: var(--font-size-m);
            font-weight: var(--font-weight-bold);
            color: var(--color-primary-700);
            text-align: left;
        }

        td,
        th {
            width: 0;
            height: var(--input-height);

            padding-inline: var(--size-16);
            white-space: nowrap;

            &:first-child {
                padding-inline-start: var(--size-4);
            }
            &:last-child {
                padding-inline-end: var(--size-4);
            }

            &.flex {
                overflow: hidden;
                width: auto;
                min-width: 25ch;
                max-width: 0;
                text-overflow: ellipsis;
            }
        }
    }
`;
