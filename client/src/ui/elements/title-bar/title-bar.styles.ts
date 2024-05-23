/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: flex;
        flex-direction: row;
        gap: var(--gl-spacing-1);
        align-items: center;
        width: 100%;
        height: var(--gl-title-bar-height);
        padding-inline: var(--gl-spacing-3);
        color: var(--color-white);
        user-select: none;
        background-color: var(--color-gray-50);
        --gl-input-height: calc(var(--gl-status-bar-height) - var(--gl-spacing-2));
        white-space: nowrap;
    }

    .spacer {
        flex: 1;
    }

    ::slotted(gl-button[slot="center"]) {
        width: 30%;
        --variant-bg: var(--color-gray-100);
        --focus-outline: none;
        overflow: hidden;
    }

    slot[name="title"] {
        font-family: var(--gl-font-sans);
        letter-spacing: var(--gl-letter-spacing-l);
        font-style: italic;
        color: var(--color-violet-700);
    }

    ::slotted(gl-button:not([slot="center"])) {
        --quiet-fg: var(--gl-button-ghost-fg);
    }
`;
