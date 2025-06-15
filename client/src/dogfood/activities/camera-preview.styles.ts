/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    gl-button-group {
        width: 100%;

        gl-button {
            --fg: var(--color-cyan-600);
            --focus-color: var(--fg);

            &[checked] {
                --fg: var(--color-pink-600);
            }
        }
    }
    div {
        display: grid;
        place-content: center;

        > * {
            grid-area: 1 / 1;
        }
    }
`;
