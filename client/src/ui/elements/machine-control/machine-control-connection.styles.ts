/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "lit";

export default css`
    sl-card {
        width: 100%;
    }

    .body {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }

    .input-group {
        display: flex;
        flex-direction: row;
        align-items: flex-end;
        gap: 0.5rem;

        & sl-input {
            flex: 1;
        }

        & sl-button[slot="suffix"] {
            margin-inline-end: 0;

            &::part(base) {
                display: grid;
                align-items: center;
                align-content: center;
                line-height: 0;
            }
            &::part(label) {
                display: block;
                line-height: 0;
                padding-inline: var(--sl-spacing-small);
            }

            & gl-icon {
                font-size: 1.5em;
            }
        }
    }

    sl-button[disabled]::part(base) {
        opacity: 1;
    }
`;
