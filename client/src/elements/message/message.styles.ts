/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --variant-bg: var(--message-bg);

        display: flex;
        flex-direction: column;

        width: fit-content;
        padding: var(--message-padding);
        border: 1px solid transparent;
        border-radius: var(--message-radius);

        color: var(--message-fg);

        background: var(--variant-bg);
    }

    [part="body"] {
        display: flex;
        flex-direction: row;
        gap: var(--spacing-4);
        align-items: stretch;
    }

    [part="icon"] {
        display: flex;
        place-items: center;
        font-size: 120%;
    }

    [part="actions"] {
        margin-top: var(--spacing-5);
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
