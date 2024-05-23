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
        height: var(--gl-status-bar-height);
        padding-inline: var(--gl-spacing-3);
        color: var(--color-white);
        user-select: none;
        background-color: var(--color-purple-500);
    }

    .spacer {
        flex: 1;
    }

    ::slotted(gl-button) {
        --quiet-fg: var(--gl-button-ghost-fg);
    }
`;
