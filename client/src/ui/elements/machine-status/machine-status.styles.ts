/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        gap: var(--sl-spacing-small);
        padding: var(--sl-spacing-x-small) var(--sl-spacing-small);
    }

    .serial-port {
        display: grid;
        gap: var(--sl-spacing-small);
        grid-template-columns: 1fr min-content;
    }

    sl-button {
        align-self: end;
    }
`;
