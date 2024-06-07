/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        gap: var(--gl-spacing-1);
        width: fit-content;
        height: 100%;
        user-select: none;
        background: var(--gl-shell-bg);
    }

    .base {
        display: flex;
        flex-direction: column;
        min-height: 100%;
        overflow-y: visible;
        overflow-x: hidden;
    }

    .separator {
        flex-grow: 1;
    }
`;
