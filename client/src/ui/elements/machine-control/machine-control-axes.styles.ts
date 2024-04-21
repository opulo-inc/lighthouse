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

    .body {
        width: 100%;
        display: grid;
        grid-template-columns: repeat(2, min-content) 1fr;
        grid-template-rows: repeat(2, auto);
        grid-template-areas:
            "xy z inputs"
            "ab z inputs";
        gap: 1rem;
        align-items: start;
    }

    .xy-jog {
        grid-area: xy;

        display: grid;
        grid-template-columns: repeat(3, 1fr);
    }

    .ab-jog {
        grid-area: ab;

        display: grid;
        grid-template-columns: repeat(3, 1fr);
    }

    .z-jog {
        grid-area: z;

        display: grid;
        grid-template-columns: 1fr;
    }

    .xyz-inputs {
        grid-area: inputs;

        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: space-between;

        & sl-input {
            max-width: 20ch;

            &::part(form-control) {
                display: grid;
                grid-template-columns: min-content 1fr;
                gap: var(--sl-spacing-3x-small) 1rem;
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
