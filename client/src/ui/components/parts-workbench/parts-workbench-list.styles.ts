/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    .ref {
        text-decoration: underline dotted;
        text-decoration-color: var(--color-secondary-600);
    }

    table {
        & tr {
            & td {
                & strong {
                    display: block;
                    color: var(--color-primary-700);
                    font-weight: var(--gl-font-weight-bold);
                }
                & code {
                    display: block;
                    color: var(--color-secondary-600);
                }
            }
            & td:last-child {
                text-align: right;
            }
        }
    }
`;
