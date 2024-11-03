/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: grid;
        grid-template: auto / 4fr min-content minmax(var(--size-container-1), 1fr);
        width: 100%;
        height: 100%;
    }

    [part="board-editor"],
    [part="side-editor"] {
        padding: var(--spacing-3);
    }

    [part="board-editor"] {
        overflow-y: auto;
    }

    .divider {
        border-right: 1px solid var(--shell-bg);
    }

    [part="side-editor"].empty {
        align-content: center;
        padding: var(--spacing-3);
        text-align: center;
    }
`;
