/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --input-height: calc(var(--status-bar-height) - var(--spacing-2));

        user-select: none;

        display: flex;
        flex-direction: row;
        gap: var(--spacing-1);
        align-items: center;

        width: 100%;
        height: var(--title-bar-height);
        padding-inline-end: var(--spacing-3);

        color: var(--color-white);
        white-space: nowrap;

        background: var(--shell-bg);
    }

    .spacer {
        flex: 1;
    }

    [part="title"] {
        display: flex;
        align-items: center;

        font-family: var(--font-decorative);
        font-size: var(--font-size-l);
        font-weight: bold;
        color: var(--title-bar-title-fg);
        /* gap: 0.25em; */
    }

    [part="title"] gl-icon {
        display: grid;
        place-items: center;
        width: var(--activity-bar-item-size);
    }

    ::slotted(gl-button[slot="center"]) {
        --variant-bg: var(--shell-main-bg);
        --focus-outline: none;

        overflow: hidden;
        width: 30%;
    }

    ::slotted(gl-button:not([slot="center"])) {
        --fg: var(--title-bar-title-fg);
        --focus-outline: none;
        --border: none;
    }
`;
