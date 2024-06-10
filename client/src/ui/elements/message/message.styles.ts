/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        background: var(--variant-bg);
        color: var(--gl-message-fg);
        border: 1px solid transparent;
        border-radius: var(--gl-message-radius);
        width: fit-content;
        padding: var(--gl-message-padding);
        display: flex;
        flex-direction: column;
        /* gap: var(--gl-spacing-5); */

        --variant-bg: var(--gl-message-bg);
    }

    [part="body"] {
        display: flex;
        flex-direction: row;
        align-items: stretch;
        gap: var(--gl-spacing-4);
    }

    [part="icon"] {
        display: flex;
        place-items: center;
        font-size: 120%;
    }

    [part="actions"] {
        margin-top: var(--gl-spacing-5);
    }

    :host([variant="primary"]) {
        --variant-bg: var(--color-primary-100);
    }
    :host([variant="secondary"]) {
        --variant-bg: var(--color-secondary-100);
    }
    :host([variant="accent"]) {
        --variant-bg: var(--color-accent-100);
    }
    :host([variant="danger"]) {
        --variant-bg: var(--color-danger-100);
    }
    :host([variant="success"]) {
        --variant-bg: var(--color-success-100);
    }
    :host([variant="ghost"]) {
        --variant-bg: var(--color-ghost-100);
    }
`;
