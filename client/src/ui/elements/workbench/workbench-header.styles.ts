/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        border-bottom: 1px solid var(--gl-shell-bg);
        width: 100%;
    }

    [part="base"] {
        padding: var(--gl-spacing-3) var(--gl-spacing-3);
        display: flex;
        flex-direction: row;
        align-items: center;
        gap: var(--gl-spacing-3);
        width: 100%;
        max-width: 100%;
        overflow: hidden;
        flex-shrink: 1;
    }

    [part="tabs"] {
        overflow: hidden;
    }

    [part="title"] {
        background: var(--color-violet-100);
        padding: var(--gl-spacing-2) var(--gl-spacing-3);
        border-radius: var(--gl-radius-m);
    }

    .spacer {
        flex: 1;
    }

    /* ::slotted(gl-button:not(:empty)) {
        --padding: var(--gl-spacing-2) var(--gl-spacing-3);
    } */
`;
