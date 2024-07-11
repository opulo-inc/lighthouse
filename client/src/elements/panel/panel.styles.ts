/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --bg: var(--color-zinc-50);
        --padding: var(--gl-spacing-4) var(--gl-spacing-4);
        --border-color: var(--color-zinc-200);
        --divider: 1px solid var(--border-color);

        display: flex;

        width: fit-content;

        background: var(--bg);
        border: 1px solid var(--border-color);
        border-radius: var(--gl-radius-m);
    }

    [part="base"] {
        display: flex;
        flex-direction: column;
        width: 100%;
        height: 100%;
    }

    [part="header"] {
        display: flex;
        gap: 0.5em;
        align-items: center;

        padding: var(--padding);

        border-bottom: var(--divider);
    }

    [part="title"] {
        font-weight: var(--gl-font-weight-bold);
    }

    [part="body"] {
        overflow: auto;
        flex: 1;
        padding: var(--padding);
    }

    [part="footer"] {
        display: flex;
        flex-direction: column;
        padding: var(--padding);
        border-top: var(--divider);
    }

    .spacer {
        flex: 1;
    }
`;
