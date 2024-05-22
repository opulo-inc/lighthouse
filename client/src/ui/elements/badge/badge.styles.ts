/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        box-sizing: border-box;
        display: inline-flex;
        place-content: center;
        width: max-content;
        padding: var(--gl-spacing-2) var(--gl-spacing-2);
        font-size: var(--gl-font-size-s);
        line-height: 1;
        color: var(--fg);
        user-select: none;
        background: var(--bg);
        border: 1px solid var(--border-color, transparent);
        border-radius: var(--gl-radius-m);

        --bg: var(--variant-bg);
        --fg: var(--color-not-black);
    }

    :host,
    :host([variant="primary"]) {
        --variant-bg: var(--color-primary-500);
        --quiet-fg: var(--color-primary-600);
    }
    :host([variant="secondary"]) {
        --variant-bg: var(--color-secondary-500);
        --quiet-fg: var(--color-secondary-600);
    }
    :host([variant="accent"]) {
        --variant-bg: var(--color-accent-500);
        --quiet-fg: var(--color-accent-600);
    }
    :host([variant="danger"]) {
        --variant-bg: var(--color-danger-500);
        --quiet-fg: var(--color-danger-600);
    }
    :host([variant="success"]) {
        --variant-bg: var(--color-success-500);
        --quiet-fg: var(--color-success-600);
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
        padding: var(--gl-spacing-2) var(--gl-spacing-3);
        border-radius: var(--gl-radius-pill);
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
