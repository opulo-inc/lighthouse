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
        flex-direction: column;
        gap: var(--gl-spacing-1);

        width: fit-content;
        height: 100%;

        background: var(--gl-shell-bg);
    }

    .base {
        overflow: hidden visible;
        display: flex;
        flex-direction: column;
        min-height: 100%;
    }

    .separator {
        flex-grow: 1;
    }
`;
