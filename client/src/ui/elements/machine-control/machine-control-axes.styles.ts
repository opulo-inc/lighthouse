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
        grid-template:
            "xy z inputs" auto
            "ab z inputs" auto / min-content min-content 1fr;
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
