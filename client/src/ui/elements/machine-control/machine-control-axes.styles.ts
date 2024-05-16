/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    sl-card {
        width: 100%;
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

        & gl-text-input {
            max-width: 20ch;
            text-align: right;
        }
    }
`;
