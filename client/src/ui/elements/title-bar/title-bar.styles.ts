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
        padding-inline-end: var(--gl-spacing-3);
        color: var(--color-white);
        white-space: nowrap;
        user-select: none;
        background: var(--gl-shell-bg);
        --gl-input-height: calc(var(--gl-status-bar-height) - var(--gl-spacing-2));
    }

    .spacer {
        flex: 1;
    }

    ::slotted(gl-button[slot="center"]) {
        width: 30%;
        --variant-bg: var(--gl-shell-main-bg);
        --focus-outline: none;
        overflow: hidden;
    }

    [part="title"] {
        display: flex;
        align-items: center;
        font-family: var(--gl-font-decorative);
        color: var(--gl-title-bar-title-fg);
        font-size: var(--gl-font-size-l);
        font-weight: bold;
        /* gap: 0.25em; */
    }

    [part="title"] gl-icon {
        width: var(--gl-activity-bar-item-size);
        display: grid;
        place-items: center;
    }

    ::slotted(gl-button:not([slot="center"])) {
        --quiet-fg: var(--gl-button-ghost-fg);
    }
`;
