/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        height: 100%;
    }

    table {
        & tr {
            & td {
                & strong {
                    display: block;
                    font-weight: var(--font-weight-bold);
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

    gl-panel.board {
        width: 100%;
    }

    label {
        display: block;
    }

    tr.status-inactive {
        color: var(--color-slate-500);
    }

    .board-properties {
        max-width: var(--size-container-3);
    }
`;
