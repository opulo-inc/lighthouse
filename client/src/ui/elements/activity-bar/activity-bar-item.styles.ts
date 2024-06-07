/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: grid;
        place-content: center;
        width: var(--gl-activity-bar-item-size);
        height: var(--gl-activity-bar-item-size);
        aspect-ratio: 1/1;
        font-size: var(--gl-font-size-xl);
        color: var(--color-gray-600);
        user-select: none;
        border: 2px solid transparent;
        flex-shrink: 0;
    }

    :host(:not([disabled]):hover) {
        color: var(--color-white);
        cursor: pointer;
    }

    :host([selected]) {
        color: var(--color-white);
        border-left: 2px solid var(--color-white);
    }

    :host([disabled]) {
        color: var(--color-gray-300);
    }
`;
