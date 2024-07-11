/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    gl-panel {
        min-width: 380px;
    }

    .body {
        display: grid;
        grid-template:
            "xy z inputs" auto
            "ab z inputs" auto / min-content min-content 1fr;
        gap: 1rem;
        align-items: start;

        width: 100%;
    }

    .xy-jog {
        display: grid;
        grid-area: xy;
        grid-template-columns: repeat(3, 1fr);
        gap: var(--gl-spacing-2);
    }

    .ab-jog {
        display: grid;
        grid-area: ab;
        grid-template-columns: repeat(3, 1fr);
        gap: var(--gl-spacing-2);
    }

    .z-jog {
        display: grid;
        grid-area: z;
        grid-template-columns: 1fr;
        gap: var(--gl-spacing-2);
    }

    .xyz-inputs {
        grid-area: inputs;

        & gl-text-field {
            max-width: 20ch;
            text-align: right;
        }
    }
`;
