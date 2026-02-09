/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        user-select: none;

        contain: paint layout;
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

    [part="overlay"] {
        pointer-events: none;
        width: 100%;
        height: 100%;
        padding: var(--spacing-3);
    }

    [part="error"] {
        padding: var(--spacing-3);
    }
`;
