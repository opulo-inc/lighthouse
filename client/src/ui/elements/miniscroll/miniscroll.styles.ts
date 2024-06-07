/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: flex;
        align-items: center;
        gap: 1px;
    }

    .scrollable-area {
        flex: 1;
    }

    .scroll-button {
        --outline-offset: -1px;
        --gl-button-radius: 0;
        --base-fg: var(--color-secondary-900);
        --disabled-fg: var(--color-secondary-500);
    }

    /* Vertical */

    :host(:not([horizontal])) {
        flex-direction: column;
        height: 100%;
    }

    :host(:not([horizontal])) .scrollable-area {
        overflow-y: hidden;
    }

    :host(:not([horizontal])) .scroll-button {
        width: 100%;
        height: 1lh;
    }

    :host(:not([horizontal])) .scroll-button::part(base) {
        width: 100%;
    }

    /* Horizontal */

    :host([horizontal]) {
        flex-direction: row;
        align-items: stretch;
        width: 100%;
    }

    :host([horizontal]) .scrollable-area {
        overflow-x: hidden;
    }

    :host([horizontal]) .scroll-button {
        --padding: 0;
        --height: auto;
        width: 2ch;
    }

    :host([horizontal]) .scroll-button::part(base) {
        width: 100%;
    }
`;
