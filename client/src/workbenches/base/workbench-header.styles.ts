/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        width: 100%;
        border-bottom: 1px solid var(--gl-shell-bg);
    }

    [part="base"] {
        overflow: hidden;
        display: flex;
        flex-direction: row;
        flex-shrink: 1;
        gap: var(--gl-spacing-3);
        align-items: center;

        width: 100%;
        max-width: 100%;
        padding: var(--gl-spacing-3) var(--gl-spacing-3);
    }

    [part="tabs"] {
        overflow: hidden;
    }

    [part="actions"] ::slotted(gl-button) {
        --height: auto;
    }

    .spacer {
        flex: 1;
    }
`;
