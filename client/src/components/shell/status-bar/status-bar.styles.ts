/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        user-select: none;

        display: flex;
        flex-direction: row;
        gap: var(--spacing-1);
        align-items: center;

        width: 100%;
        height: var(--status-bar-height);
        padding-inline: var(--spacing-3);

        color: var(--color-white);

        background: var(--status-bar-bg);
    }

    .spacer {
        flex: 1;
    }

    ::slotted(gl-button) {
        --quiet-fg: var(--button-ghost-fg);
    }
`;
