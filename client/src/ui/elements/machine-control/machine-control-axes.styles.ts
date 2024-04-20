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
        width: 100%;
        display: grid;
        grid-template-columns: repeat(3, min-content);
        gap: 1rem;
    }

    sl-button {
        width: var(--sl-input-height-medium);
        height: var(--sl-input-height-medium);

        &::part(base) {
            width: 100%;
            height: 100%;
            display: grid;
            align-items: center;
            align-content: center;
            line-height: 0;
        }
        &::part(label) {
            display: block;
            line-height: 0;
        }
    }

    .xy-jog {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
    }

    .z-jog {
        display: grid;
        grid-template-columns: 1fr;
    }

    .xyz-inputs {
        display: block;

        & sl-input {
            --gap-width: 1rem;
            &::part(form-control) {
                display: grid;
                grid-template-columns: min-content 14ch;
                gap: var(--sl-spacing-3x-small) var(--gap-width);
                align-items: center;
            }
            &::part(input) {
                text-align: right;
                width: 100%;
            }

            span {
                user-select: none;
            }
        }
    }
`;
