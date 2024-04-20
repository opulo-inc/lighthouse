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
        flex-direction: row;
        gap: 1rem;
    }

    .group {
        display: flex;
        flex-direction: column;
        width: 100%;
    }

    h2 {
        all: unset;
        font: inherit;
        font-weight: bold;
    }

    sl-switch {
        &::part(base) {
            display: flex;
            flex-direction: row-reverse;
            justify-content: space-between;
        }

        &::part(label) {
            font-size: var(--sl-input-label-font-size-medium);
            line-height: inherit;
            margin-inline: 0;
        }
    }

    .input-group {
        & sl-input {
            /* width: 100%; */
            width: 20ch;

            &::part(input) {
                width: 100%;
            }

            & sl-button {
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
    }
`;
