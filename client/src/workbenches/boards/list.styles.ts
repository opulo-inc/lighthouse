/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        padding: var(--gl-spacing-3);
    }

    .ref {
        text-decoration: underline dotted;
        text-decoration-color: var(--color-secondary-600);
    }

    table {
        & .column-parts,
        .column-fiducials,
        .column-actions {
            width: 12ch;
        }

        & tr {
            & td {
                & strong {
                    display: block;
                    font-weight: var(--gl-font-weight-bold);
                    color: var(--color-primary-700);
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
