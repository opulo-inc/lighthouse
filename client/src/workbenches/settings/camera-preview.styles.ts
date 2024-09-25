/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    [part="base"] {
        width: 100%;
        aspect-ratio: 16/9;
        background: var(--color-purple-300);
        display: grid;
        place-items: center;
        overflow: hidden;
    }

    img {
        width: 100%;
        max-width: 100%;
        height: auto;
        object-fit: contain;
    }
`;
