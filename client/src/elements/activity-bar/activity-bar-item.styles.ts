/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        user-select: none;

        display: grid;
        flex-shrink: 0;
        place-content: center;

        aspect-ratio: 1/1;
        width: var(--gl-activity-bar-item-size);
        height: var(--gl-activity-bar-item-size);

        font-size: var(--gl-font-size-xl);
        color: var(--color-gray-600);

        border: 2px solid transparent;
    }

    :host(:not([disabled]):hover) {
        cursor: pointer;
        color: var(--color-white);
    }

    :host([selected]) {
        color: var(--color-white);
        border-left: 2px solid var(--color-white);
    }

    :host([disabled]) {
        color: var(--color-gray-300);
    }
`;
