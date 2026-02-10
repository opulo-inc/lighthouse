/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --bg: var(--variant-bg);
        --fg: var(--color-black);

        user-select: none;

        display: inline-flex;
        place-content: center;

        box-sizing: border-box;
        width: max-content;
        padding: var(--spacing-2) var(--spacing-2);
        border: 1px solid var(--border-color, transparent);
        border-radius: var(--radius-m);

        font-size: var(--font-size-s);
        line-height: 1;
        color: var(--fg);

        background: var(--bg);

        contain: content;
    }

    :host,
    :host([variant="primary"]) {
        --variant-bg: var(--color-primary-600);
        --quiet-fg: var(--color-primary-700);
    }
    :host([variant="secondary"]) {
        --variant-bg: var(--color-secondary-600);
        --quiet-fg: var(--color-secondary-700);
    }
    :host([variant="accent"]) {
        --variant-bg: var(--color-accent-600);
        --quiet-fg: var(--color-accent-700);
    }
    :host([variant="danger"]) {
        --variant-bg: var(--color-danger-600);
        --quiet-fg: var(--color-danger-700);
    }
    :host([variant="success"]) {
        --variant-bg: var(--color-success-600);
        --quiet-fg: var(--color-success-700);
    }
    :host([variant="ghost"]) {
        --variant-bg: transparent;
        --fg: var(--color-gray-950);
        --quiet-fg: var(--color-gray-950);
    }

    :host([quiet]) {
        --fg: var(--quiet-fg);
        --bg: transparent;
        --border-color: var(--fg);
    }
    :host([quiet][variant="ghost"]) {
        --border-color: transparent;
    }

    :host([pill]) {
        padding: var(--spacing-2) var(--spacing-3);
        border-radius: var(--radius-pill);
    }

    :host([pulse]) {
        animation: pulse 1.5s infinite;
    }

    @keyframes pulse {
        0% {
            box-shadow: 0 0 0 0 var(--bg);
        }
        70% {
            box-shadow: 0 0 0 0.5rem transparent;
        }
        100% {
            box-shadow: 0 0 0 0 transparent;
        }
    }
`;
