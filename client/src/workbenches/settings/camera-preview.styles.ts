/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    [part="base"] {
        user-select: none;

        overflow: hidden;
        display: grid;
        grid-template-rows: 100%;
        place-items: center;

        aspect-ratio: 16/9;
        width: 100%;

        background: var(--color-purple-300);

        * {
            grid-area: 1/1;
        }
    }

    img {
        width: 100%;
        max-width: 100%;
        height: 100%;
        object-fit: contain;
    }

    [part="error"] {
        padding: var(--spacing-6);
        color: var(--color-white);
        background-color: var(--color-black);
    }
`;
