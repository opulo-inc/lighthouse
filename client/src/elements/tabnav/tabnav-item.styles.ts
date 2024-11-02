/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --fg: var(--fg-base, white);
        --bg: var(--bg-base, transparent);
        --cursor: inherit;

        cursor: var(--cursor);
        user-select: none;

        display: flex;
        flex-direction: row;
        gap: var(--gl-spacing-2);
        align-items: center;

        height: 100%;
        padding: var(--gl-spacing-2) var(--gl-spacing-3);

        color: var(--fg);

        background: transparent;
        border-bottom: 2px solid var(--bg);

        transition: var(--gl-duration-s) border;
    }

    :host(:last-of-type) {
        border-right: none;
    }

    [part="icon"] {
        color: var(--color-secondary-600);
    }

    [part="label"] {
        overflow: hidden;
        flex-shrink: 0;

        max-width: 12ch;

        text-overflow: ellipsis;
        white-space: nowrap;
    }

    :host([selected]) {
        --fg: var(--fg-selected, inherit);
        --bg: var(--bg-selected, inherit);
    }
    :host([disabled]) {
        --cursor: revert;
        --fg: var(--fg-disabled, inherit);
        --bg: var(--bg-disabled, inherit);
    }
    :host(:not([disabled]):hover) {
        --cursor: pointer;
        --fg: var(--fg-hover, inherit);
        --bg: var(--bg-hover, inherit);
    }
    :host(:focus) {
        outline: none;
    }
`;
