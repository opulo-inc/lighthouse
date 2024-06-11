/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --bg: var(--gl-shell-bg);
        --padding: var(--gl-spacing-4) var(--gl-spacing-4);

        background: var(--bg);
        border-radius: var(--gl-radius-m);
        border: 1px solid var(--color-black);
    }

    [part="header"] {
        border-bottom: 1px solid black;
        padding: var(--padding);
        font-weight: var(--gl-font-weight-bold);
    }

    [part="body"] {
        padding: var(--padding);
    }

    :host([fit-content]) {
        width: fit-content;
    }
`;
